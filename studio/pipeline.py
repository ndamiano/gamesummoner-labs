"""A game made by a studio whose process is this program, described in pipeline.md. The model is asked one thing at a
time in a fresh context that ends when it replies with no tool call, and what it leaves is a file: creative writes the
premise, the director breaks it into milestones, and then for each milestone each lead in turn (creative, ux,
engineering) writes its tickets and a new worker does each one, in order. An engineering worker's ticket is checked
when it finishes (every file parses, the page loads, the whole node test suite passes inside ten seconds) and sent back once if it fails. At the end of
a milestone the game is checked whole, repaired if it does not start, played once by a reviewer, and what the reviewer
found is fixed as one ticket per discipline. A milestone is served as soon as its tickets are done and it passes its checks, and again when it is fixed and
committed; the run ends when the plan is built or the money or the hours are gone. Progress is <label>/line.json and each context is saved every turn in
state/, so `resume` carries on. Everything the model is told is a text file in prompts/pipeline/, plus the acting and
call descriptions it shares with studio.py, whose tools and helpers it uses.
usage: pipeline.py start|resume <label>"""
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import studio as lab
import models
import tidy
from studio import tiers

from config import llm_models
from lib.paths import OUTPUT, SRC
from llm_clients.connector import LLMConnector
from llm_clients.message_builder import MessageBuilder
from maestro.codegen import assets, build_steps, snapshots
from maestro.codegen.build_state import BuildCursor
from maestro.codegen.pyexec import runner
from maestro.codegen.run import create_run, open_ask
from maestro.codegen.staging import game_dir, seed_vendor, stage_for_play
from maestro.codegen.tools import build_tools
from maestro.state import RunState
from maestro.tool_calls import parse_tool_calls
from tools.execution_context import run_scope
from workqueue import client as workqueue_client

DIRECTOR, LEADS = lab.DIRECTOR, ("creative", "ux", "engineering")
CALLS = {"creative": ["view_image", "view_model", "blender"], "ux": ["view_image", "screenshot", "mock"],
         "engineering": ["view_image", "view_model", "screenshot", "test"], DIRECTOR: ["view_image", "view_model", "screenshot"]}
SAID = {**lab.SAID, "test": (), "view_model": ("path",), "blender": ("script", "out")}
NODE = shutil.which("node") or str(Path.home() / ".nvm/versions/node/v22.22.0/bin/node")
TEST_SECONDS = 10
SUITE_CHARS = 6000
PLAY_SECONDS = 10
TURNS = 150
WORK_BACK = 1
FILE_BACK = 2
REPAIRS = 2
ART_SECONDS = 30 * 60
TICK = 15
RESULT_POLL = 0.02
ENGINE_EXITS = 2
CUTS = 2
CUT_SLACK = 64
RETRY = 60
SYNTH = "934b378"
OUT_CHARS = 20_000
BRIEF_CHARS = 120_000
NAMED = re.compile(r"(?<![\w/.-])((?:[\w-]+/)*[\w.-]+\.(?:js|json|md|html|css|txt))\b")


class Over(Exception):
    pass


def text(name, **slots):
    return lab.text(f"pipeline/{name}", **slots)


def said_whole(run):
    """runner.run, telling the model when what its program printed was cut at the limit."""
    def ran(code, tools, root, *args, **kwargs):
        outcome = run(code, tools, root, *args, **kwargs)
        if len(outcome.stdout) >= runner.MAX_STDOUT:
            outcome.stdout += "\n\n" + text("output_cut", chars=runner.MAX_STDOUT)
        return outcome
    return ran


runner.MAX_STDOUT = OUT_CHARS
runner.run = said_whole(runner.run)


def without_reminder(history):
    """Drops a user message that closes the history straight after a tool result; says whether it did."""
    if len(history) > 2 and history[-1]["role"] == "user" and history[-2]["role"] == "tool":
        history.pop()
        return True
    return False


class Step:
    screenshot, view_image, mock = lab.Agent.screenshot, lab.Agent.view_image, lab.Agent.mock

    def __init__(self, line, name, seat, system, opening, worker=False, brief=""):
        self.line = self.team = line
        self.name, self.lead, self.opening = name, seat, opening
        self.inside, self.shown, self.told = True, [], [opening]
        self.failed = self.cut = 0
        self.tools = {**lab.owned_tools(line.tools, seat), **{call: self.spoken(call) for call in CALLS[seat]}}
        played = self.tools["play"]

        def play(js, seconds=PLAY_SECONDS):
            return played(js=js, seconds=min(float(seconds), PLAY_SECONDS))
        self.tools["play"] = play
        if not worker:
            self.tools["generate_media"] = lambda **_: {"ok": False, "error": text("art_is_a_ticket")}
            if "blender" in self.tools:
                self.tools["blender"] = lambda **_: text("art_is_a_ticket")
        self.saved = line.out / "state" / f"{name}.json"
        if self.saved.exists():
            self.cursor = BuildCursor(**json.loads(self.saved.read_text(encoding="utf-8")))
            return
        calls = "\n".join(textwrap.indent(lab.text(f"calls/{call}"), "    ") for call in CALLS[seat])
        self.cursor = BuildCursor(build_id=line.build, max_steps=10 ** 9)
        self.cursor.started = True
        self.cursor.system = "\n\n".join([system, text("acting", calls=text("calls") + "\n\n" + calls, play_seconds=PLAY_SECONDS)])
        self.cursor.history = [{"role": "user", "content": "\n\n".join(filter(None, [opening, brief]))}]

    def spoken(self, name):
        def call(**kw):
            answer, image = getattr(self, name)(kw)
            if image:
                self.shown.append((name, image))
            return answer
        call.__signature__ = inspect.Signature([inspect.Parameter(arg, inspect.Parameter.POSITIONAL_OR_KEYWORD)
                                                for arg in SAID[name]])
        return call

    def test(self, args):
        return self.line.suite() or text("suite_passed"), None

    def inside_project(self, named, suffix):
        root = self.line.root.resolve()
        path = (root / str(named or "")).resolve()
        return path if root in path.parents and path.suffix.lower() == suffix else None

    def view_model(self, args):
        path = self.inside_project(args.get("path"), ".glb")
        if not path or not lab.is_file(path):
            return text("model_missing", path=args.get("path")), None
        if not models.is_glb(path):
            return text("model_not_glb", path=args["path"]), None
        shots = self.line.out / "shots"
        taken = len(list(shots.glob(f"{self.name}-{self.cursor.turn:04d}-model-*.png")))
        said, sheet = models.report(path, shots / f"{self.name}-{self.cursor.turn:04d}-model-{taken}.png")
        return text("model_seen", path=args["path"], said=said), sheet

    def blender(self, args):
        script, out = self.inside_project(args.get("script"), ".py"), self.inside_project(args.get("out"), ".glb")
        if not script or not lab.is_file(script):
            return text("blender_script", script=args.get("script")), None
        made = {e.get("file") for e in assets.read_manifest(self.line.run_dir)}
        if not out or out.parent != self.line.root.resolve() / "assets" or f"assets/{out.name}" in made:
            return text("blender_out", out=args.get("out")), None
        with tempfile.TemporaryDirectory() as work:
            ran, log = models.blender(script, work, self.line.root.resolve())
            wrote = Path(work) / "model.glb"
            if not ran or not wrote.exists() or not models.is_glb(wrote):
                why = "" if not ran else "\n\n(the script finished and " + (
                    "what it wrote at os.environ[\"OUT\"] is not a binary .glb file)" if wrote.exists()
                    else "nothing was written at os.environ[\"OUT\"])")
                return text("blender_failed", log=log[-models.LOG_CHARS:] + why), None
            out.parent.mkdir(exist_ok=True)
            shutil.copy2(wrote, out)
        return self.view_model({"path": f"assets/{out.name}"})

    def save(self):
        self.saved.parent.mkdir(parents=True, exist_ok=True)
        fresh = self.saved.with_suffix(".tmp")
        fresh.write_text(json.dumps(asdict(self.cursor), ensure_ascii=False), encoding="utf-8")
        os.replace(fresh, self.saved)

    def say(self, body, image=None):
        self.told.append(body)
        history = self.cursor.history
        last = history[-1]
        if image is None and len(history) > 1 and last["role"] == "user" and "image" not in last:
            last["content"] += "\n\n" + body
        else:
            history.append({"role": "user", "content": body,
                            **({"image": str(image), "turn": self.cursor.turn} if image else {})})

    def unbrief(self):
        """Takes the files that came with the ticket out of the first message, which trimming keeps: they are as the
        files stood when it started, and kept they would fill the room the trim made."""
        first, head = self.cursor.history[0], "\n\n" + text("brief").splitlines()[0]
        if first["role"] == "user" and head in first["content"]:
            first["content"] = first["content"][:first["content"].index(head)]

    def sendable(self):
        out = []
        for m in self.cursor.history:
            if "image" in m:
                fresh = self.cursor.turn - m["turn"] < lab.IMAGE_TURNS and Path(m["image"]).exists()
                content = lab.shown(m["content"], m["image"]) if fresh else m["content"] + " (no longer shown)"
                m = {"role": m["role"], "content": content}
            out.append(m)
        return out

    def turn(self):
        c, line = self.cursor, self.line
        before = c.compacted
        cap = build_steps._infer(line.run_dir, c, line.ctx).max_tokens
        if c.compacted > before:
            self.unbrief()
            self.say(text("recall", opening=self.opening))
        sent, told = len(c.history), self.told
        result = line.ask(self.name, MessageBuilder(c.system).extend(self.sendable()).build(), lab.SCHEMAS, cap)
        if result.get("error"):
            tiers.log(f"{self.name}: the turn failed: {result['error']}")
            self.failed += 1
            if any(marker in result["error"] for marker in (*build_steps._PROMPT_REFUSED, "exceeds the context")):
                c.prompt_tokens = line.ctx
            elif "the engine exited" in result["error"] and self.failed >= ENGINE_EXITS:
                if without_reminder(c.history):
                    tiers.log(f"{self.name}: the engine has exited on this request {self.failed} times, asking again without the reminder that follows the last tool result")
                else:
                    tiers.log(f"{self.name}: the engine has exited on this request {self.failed} times, trimming the context to change it")
                    c.prompt_tokens = line.ctx
            elif "compute budget" in result["error"]:
                raise Over(result["error"])
            else:
                time.sleep(RETRY)
            return None
        self.failed = 0
        usage = result.get("usage") or {}
        if usage.get("prompt_tokens"):
            c.prompt_tokens = usage["prompt_tokens"]
            c.chars_per_token = (len(c.system) + sum(len(json.dumps(m)) for m in c.history)) / c.prompt_tokens
        c.logged = sent
        message = (result.get("choices") or [{}])[0].get("message") or {}
        content = message.get("content") or ""
        calls = [tc for tc in (message.get("tool_calls") or []) if tc.get("function", {}).get("name")]
        calls = calls or parse_tool_calls(content, lab.SCHEMAS)
        if not calls and usage.get("completion_tokens", 0) >= cap - CUT_SLACK and self.cut < CUTS:
            self.cut += 1
            tiers.log(f"{self.name}: a reply with no call ran to its {cap}-token limit, so it is not a report; trimming the context and asking again")
            c.prompt_tokens = line.ctx
            return None
        c.turn += 1
        reply = {"role": "assistant", "content": content}
        if message.get("reasoning_content"):
            reply["reasoning_content"] = message["reasoning_content"]
        self.told = []
        if not calls:
            c.history.append(reply)
            line.record(self.name, c.turn, usage, told, c.history[sent:])
            return content.strip() or "(nothing was reported)"
        if len(content) > 2000:
            reply["content"] = "[…analysis truncated…]\n" + content[-2000:]
        call = {**calls[0], "id": calls[0].get("id") or f"call_{self.name}_{c.turn}"}
        c.history.append({**reply, "tool_calls": [call]})
        self.apply(call)
        if len(calls) > 1:
            self.say(lab.text("events/one_call", n=len(calls) - 1))
        line.record(self.name, c.turn, usage, told, c.history[sent:])
        return None

    def apply(self, tc):
        c, line = self.cursor, self.line
        if tc["function"]["name"] != "python":
            return c.history.append({"role": "tool", "tool_call_id": tc["id"],
                                     "content": lab.text("events/no_tool", call=tc["function"]["name"])})
        draws, self.shown = self.lead == "creative", []
        before = line.renders() if draws else set()
        started = time.time() - 1
        build_steps._apply(self.tools, c, tc, line.run_dir)
        gone, notes, big = tidy.swept(line.root, started)
        if notes:
            self.say(text("notes_removed", files=", ".join(f"`{name}` ({keys} keys)" for name, keys in notes.items())))
        if gone:
            self.say(text("comments_removed", files=", ".join(f"`{name}` ({lines} lines)" for name, lines in gone.items())))
        if big:
            self.say(text("too_big", limit=tidy.LIMIT // 1000, files=line.sizes(big)))
        asked = line.renders() - before if draws else set()
        if asked:
            self.say(line.landed(self.name, asked))
        for name, image in self.shown:
            self.say(f"What {name} shows:", image=image)

    def run(self, wrong=lambda: None, back=FILE_BACK):
        """Turns until a reply with no call. What `wrong` then finds is told to the same context, `back` times at
        most. Answers the last reply and what was still wrong."""
        with run_scope(self.line.run, self.line.build):
            while True:
                self.line.watch(self.name)
                if self.cursor.turn >= TURNS:
                    return f"(stopped after {TURNS} turns without finishing)", wrong()
                report = self.turn()
                self.save()
                if report is None:
                    continue
                found = wrong()
                if not found or back <= 0:
                    return report, found
                back -= 1
                self.say(found)


class Line:
    git, commit, map = lab.Team.git, lab.Team.commit, lab.Team.map
    append, record, renders, piece = lab.Team.append, lab.Team.record, lab.Team.renders, lab.Team.piece

    def __init__(self, out, state, build, ask, ctx, watch=lambda name: None, revive=lambda: None, serve=lambda tag: None):
        self.out, self.run, self.run_dir, self.build = out, state.run_id, state.run_dir, build
        self.ask, self.ctx, self.watch, self.revive, self.serve = ask, ctx, watch, revive, serve
        self.ask_text = (out / "ask.txt").read_text(encoding="utf-8").strip()
        self.lock, self.writing = threading.RLock(), threading.Lock()
        self.tools = build_tools(state, build)
        self.root = game_dir(self.run_dir)
        self.ended = None
        self.proved = (None, [])
        kept = out / "line.json"
        self.book = json.loads(kept.read_text(encoding="utf-8")) if kept.exists() else {
            "done": [], "plan": [], "tickets": [], "reviews": {}, "milestones": [], "served": None}

    def keep(self):
        fresh = self.out / "line.tmp"
        fresh.write_text(json.dumps(self.book, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(fresh, self.out / "line.json")

    def once(self, name, step):
        if name not in self.book["done"]:
            step()
            self.book["done"].append(name)
            self.keep()

    def read(self, path):
        path = self.root / path
        return path.read_text(encoding="utf-8").strip() if path.exists() else ""

    def rows(self, path, keys, allowed=None):
        """The list a step was asked to write at path, or what is wrong with it."""
        if not (self.root / path).exists():
            return None, text("missing", path=path)
        try:
            rows = json.loads(self.read(path))
        except ValueError as error:
            return None, text("invalid", path=path, why=f"it is not JSON ({error})")
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            return None, text("invalid", path=path, why="it is not a JSON list of objects")
        for i, row in enumerate(rows, 1):
            empty = [key for key in keys if not str(row.get(key) or "").strip()]
            if empty:
                return None, text("invalid", path=path, why=f"item {i} has no {', '.join(empty)}")
            if allowed and row[keys[0]] not in allowed:
                return None, text("invalid", path=path, why=f"item {i} has {keys[0]} {row[keys[0]]!r}, which is not one of {', '.join(allowed)}")
        return [{key: str(row[key]).strip() for key in keys} for row in rows], None

    def tickets(self, path, keys):
        """The tickets a lead was asked to write, one JSON file each in the folder at path, in the order of their
        names; an empty object stands for none. Answers them, or what is wrong."""
        folder = self.root / path
        files = sorted(folder.glob("*.json")) if folder.is_dir() else []
        if not files:
            return None, text("missing", path=f"{path}/")
        rows = []
        for file in files:
            name = f"{path}/{file.name}"
            try:
                row = json.loads(file.read_text(encoding="utf-8"))
            except ValueError as error:
                return None, text("invalid", path=name, why=f"it is not JSON ({error})")
            if not isinstance(row, dict):
                return None, text("invalid", path=name, why="it is not a JSON object")
            empty = [key for key in keys if not str(row.get(key) or "").strip()]
            if row and empty:
                return None, text("invalid", path=name, why=f"it has no {', '.join(empty)}")
            if row:
                rows.append({key: str(row[key]).strip() for key in keys})
        return rows, None

    def brief(self, t):
        """What a worker would read first, given with its ticket: the guides, engineering's layout for an engineering
        ticket, and the project's text files the ticket names, as they stand, while they fit in BRIEF_CHARS."""
        root = self.root.resolve()
        named = [f"docs/guides/{p.name}" for p in sorted((root / "docs" / "guides").glob("*.md"))]
        named += ["design/engineering/build.md"] if t["lead"] == "engineering" else []
        shown, left, room = [], [], BRIEF_CHARS
        for path in dict.fromkeys(named + NAMED.findall(t["what"])):
            file = (root / path).resolve()
            if (root not in file.parents or not file.is_file() or file.suffix not in tidy.TEXT
                    or path.startswith("lib/") or file.name in lab.SEEDED):
                continue
            body = file.read_text(encoding="utf-8", errors="replace").strip()
            if len(body) > room:
                left.append(path)
                continue
            room -= len(body)
            shown.append(f"=== {path} ===\n{body}")
        said = [text("brief", files="\n\n".join(shown))] if shown else []
        return "\n\n".join(said + ([text("brief_left", files=", ".join(left))] if left else []))

    def landed(self, name, asked):
        until, stalled = time.time() + ART_SECONDS, time.time() + tiers.STALL
        while self.renders() & asked and time.time() < until:
            if time.time() > stalled:
                tiers.log(f"{name}: art has not landed for a while, restarting the GPU runner")
                self.revive()
                stalled = time.time() + tiers.STALL
            time.sleep(TICK)
            if int(until - time.time()) % 300 < TICK:
                tiers.log(f"{name}: waiting on art: {', '.join(sorted(self.renders() & asked))}")
        entries = {e["id"]: e for e in assets.read_manifest(self.run_dir)}
        return lab.text("events/art_landed", lines="\n".join(self.piece(i, entries.get(i)) for i in sorted(asked)))

    def plan_lines(self):
        return "\n".join(f"{i}. {m['name']}: {m['player_can']}" for i, m in enumerate(self.book["plan"], 1))

    def about(self, n):
        m = self.book["plan"][n - 1]
        return {"n": n, "called": m["name"], "player_can": m["player_can"], "premise": self.read("design/creative/premise.md"),
                "plan": self.plan_lines(), "map": self.map()}

    def premise(self):
        path = "design/creative/premise.md"
        step = Step(self, "premise", "creative", "\n\n".join([text("lead", lead="creative"), text("creative")]),
                    text("premise", ask=self.ask_text))
        _, wrong = step.run(lambda: None if self.read(path) else text("missing", path=path))
        if wrong:
            raise Over("no premise was written")
        self.commit("creative", "the premise")

    def plan(self):
        path = "design/director/plan.json"
        keys = ("name", "player_can")
        step = Step(self, "plan", DIRECTOR, text("director"), text("plan", premise=self.read("design/creative/premise.md")))

        def wrong():
            rows, said = self.rows(path, keys)
            return said or (None if rows else text("invalid", path=path, why="it has no milestones"))
        if step.run(wrong)[1]:
            raise Over("no plan was written")
        self.book["plan"] = self.rows(path, keys)[0]
        self.commit(DIRECTOR, "the plan")
        tiers.log(f"plan: {len(self.book['plan'])} milestones\n{self.plan_lines()}")

    def ticket(self, n, lead, kind, title, what, done):
        t = {"id": f"T{len(self.book['tickets']) + 1}", "milestone": n, "lead": lead, "kind": kind, "title": title,
             "what": what, "done": done, "status": "open", "report": "", "failed": ""}
        self.book["tickets"].append(t)
        self.keep()
        tiers.log(f"ticket {t['id']} for {lead}, milestone {n} ({kind}): {title}")
        return t

    def ticketing(self, n, lead):
        path = f"design/{lead}/tickets-m{n}"
        keys = ("title", "what", "done")
        step = Step(self, f"m{n}-{lead}-lead", lead, "\n\n".join([text("lead", lead=lead), text(lead)]),
                    text("tickets", lead=lead, **self.about(n)))
        if step.run(lambda: self.tickets(path, keys)[1])[1]:
            return tiers.log(f"milestone {n}: {lead} wrote no usable tickets")
        for row in self.tickets(path, keys)[0]:
            self.ticket(n, lead, "planned", **row)
        self.commit(lead, f"milestone {n}: {lead}'s tickets")

    def work(self, t):
        builds = t["lead"] == "engineering"
        opening = text("ticket", **{**self.about(t["milestone"]), **t})
        if builds:
            opening += "\n\n" + text("ticket_check", id=t["id"], seconds=TEST_SECONDS)
        step = Step(self, t["id"], t["lead"], "\n\n".join([text("worker", lead=t["lead"]), text(t["lead"])]), opening,
                    worker=True, brief=self.brief(t))

        def wrong():
            lines = [*(self.checked(t) if builds else []), *self.oversized()]
            return text("check_failed", lines="\n".join(f"- {line}" for line in lines)) if lines else None
        t["report"], failed = step.run(wrong, WORK_BACK)
        t["status"], t["failed"], t["turns"] = "done", failed or "", step.cursor.turn
        self.keep()
        self.commit(t["lead"], f"{t['id']}: {t['title']}")
        tiers.log(f"ticket {t['id']} done in {step.cursor.turn} turns" + (", still failing its checks" if failed else ""))

    def sizes(self, big):
        return ", ".join(f"`{name}` ({size // 1000} KB)" for name, size in big.items())

    def oversized(self):
        big = tidy.oversized(self.root)
        return [f"these files are over the {tidy.LIMIT // 1000} KB a file may be, and each is to be split into smaller files: {self.sizes(big)}"] if big else []

    def suite(self):
        """Runs every test in tests/ under node, which may read the project and nothing else. Answers what is wrong."""
        if not list((self.root / "tests").glob("*.test.js")):
            return text("suite_missing")
        (self.root / "package.json").write_text('{"type": "module"}\n', encoding="utf-8")
        try:
            done = subprocess.run([NODE, "--experimental-permission", f"--allow-fs-read={self.root}", "--no-warnings",
                                   "--experimental-test-isolation=none", "--test", "--test-reporter=spec"],
                                  cwd=self.root, capture_output=True, text=True, timeout=TEST_SECONDS)
        except subprocess.TimeoutExpired:
            return text("suite_slow", seconds=TEST_SECONDS)
        if done.returncode:
            said = (done.stdout + done.stderr).strip()
            return text("suite_failed", said=said if len(said) <= SUITE_CHARS else "[…]\n" + said[-SUITE_CHARS:])

    def loads(self, presses):
        code = [f["path"] for f in self.tools["list_files"]()["files"] if f["path"].endswith(".js")
                and f["path"] not in lab.SEEDED and not f["path"].startswith(("lib/", "design/", "docs/"))]
        lines = [f"{path}: {said}" for path, said in self.tools["check_syntax"](paths=code)["checked"].items() if said != "OK"]
        if not (self.root / "index.html").exists():
            return [*lines, "there is no index.html, so there is no game to load"]
        try:
            done = subprocess.run([sys.executable, str(HERE / "probe.py")], capture_output=True, text=True, timeout=180,
                                  input=json.dumps({"root": str(self.root)}), env={**os.environ, "PYTHONPATH": str(SRC)})
            found = json.loads(done.stdout)
        except (subprocess.TimeoutExpired, ValueError):
            return [*lines, "the page stopped responding when it was loaded"]
        if not found["ok"]:
            return [*lines, f"the page could not be loaded: {found['error']}"]
        lines += [f"the page threw: {error}" for error in found["errors"]]
        if not found["loaded"]:
            return lines or ["the page did not load"]
        if not found["game"]:
            lines.append("window.__game never appeared within 10 seconds of load")
        elif not found["steps"]:
            lines.append("window.__game.step is not a function, so nothing can move the game's time")
        elif presses and not found["moved"]:
            lines.append("on a fresh load, a click in the middle of the screen, Enter, Space, the arrow keys and WASD "
                         "changed nothing on the screen and nothing in window.__game.state: the game does not start")
        return lines

    def checked(self, t):
        path = f"tests/{t['id']}.test.js"
        lines = self.loads(presses=False)
        if not self.read(path):
            return [*lines, f"{path}, the tests of this ticket, is not written"]
        return [*lines, *filter(None, [self.suite()])]

    def sound(self):
        tree = self.git("harness", [["rev-parse", "HEAD"], ["status", "--porcelain"]])
        if self.proved[0] != tree:
            self.proved = (tree, [*self.loads(presses=True), *filter(None, [self.suite()])])
        return self.proved[1]

    def mend(self, n):
        """Works the milestone's open tickets, then repairs what the whole-game checks find. Answers what still fails."""
        while True:
            for t in [t for t in self.book["tickets"] if t["milestone"] == n and t["status"] == "open"]:
                self.work(t)
            failing = self.sound()
            repairs = sum(1 for t in self.book["tickets"] if t["milestone"] == n and t["kind"] == "repair")
            if not failing or repairs >= REPAIRS:
                return failing
            self.ticket(n, "engineering", "repair", text("repair_title", n=n),
                        text("repair_what", lines="\n".join(f"- {line}" for line in failing)), text("repair_done"))

    def review(self, n):
        path = f"design/director/review-m{n}.json"
        keys = ("discipline", "what")
        step = Step(self, f"m{n}-review", DIRECTOR, text("reviewer"), text("review", **self.about(n)))
        _, wrong = step.run(lambda: self.rows(path, keys, LEADS)[1])
        found = [] if wrong else self.rows(path, keys, LEADS)[0]
        self.commit(DIRECTOR, f"milestone {n}: the review")
        self.book["reviews"][str(n)] = {"found": found, "base": self.git("harness", [["rev-parse", "HEAD"]]).strip()}
        tiers.log(f"milestone {n} reviewed: {len(found)} found" + (", but the review file could not be used" if wrong else ""))

    def fix(self, n, lead):
        review = self.book["reviews"][str(n)]
        if any(t["milestone"] == n and t["lead"] == lead and t["kind"] == "fix" for t in self.book["tickets"]):
            return
        mine = [f"- {f['what']}" for f in review["found"] if f["discipline"] == lead]
        parts = [text("fix_what", n=n, lead=lead, lines="\n".join(mine))] if mine else []
        if lead == "engineering":
            said = self.git("harness", [["diff", "--name-only", review["base"], "HEAD"]]).splitlines()
            changed = [path for path in said if path.startswith(("design/creative/", "design/ux/", "data/"))]
            if changed:
                parts.append(text("fix_changed", files="\n".join(changed)))
        if parts:
            self.ticket(n, lead, "fix", text("fix_title", n=n), "\n\n".join(parts), text("fix_done"))

    def show(self, n):
        self.serve("")
        self.book["served"] = n
        self.keep()

    def built(self, n):
        if self.mend(n):
            return tiers.log(f"milestone {n} built, failing its checks, not served")
        self.show(n)
        tiers.log(f"milestone {n} built and served, before its review")

    def milestone(self, n):
        tiers.log(f"milestone {n} starts: {self.book['plan'][n - 1]['name']}")
        for lead in LEADS:
            self.once(f"m{n}-{lead}-tickets", lambda: self.ticketing(n, lead))
            for t in [t for t in self.book["tickets"] if t["milestone"] == n and t["lead"] == lead and t["status"] == "open"]:
                self.work(t)
        self.once(f"m{n}-built", lambda: self.built(n))
        self.once(f"m{n}-review", lambda: self.review(n))
        for lead in LEADS:
            self.once(f"m{n}-fix-{lead}", lambda: self.fix(n, lead))
            self.mend(n)
        failing = self.mend(n)
        self.commit("harness", f"milestone {n}" + (" (failing its checks)" if failing else ""))
        commit = self.git("harness", [["rev-parse", "HEAD"]]).strip()
        self.book["milestones"].append({"n": n, "closed": not failing, "failing": failing, "commit": commit, "at": time.time()})
        self.keep()
        if not failing:
            self.show(n)
        tiers.log(f"milestone {n} " + ("closed and served" if not failing else "left open, failing: " + "; ".join(failing)))

    def work_through(self):
        try:
            self.once("premise", self.premise)
            self.once("plan", self.plan)
            for n in range(len(self.book["milestones"]) + 1, len(self.book["plan"]) + 1):
                self.milestone(n)
            self.ended = {"by": "harness", "summary": "every milestone in the plan was built"}
        except Over as over:
            self.ended = {"by": "budget", "summary": str(over)}
        tiers.log(f"ended by {self.ended['by']}: {self.ended['summary']}")


def start(out):
    ask = (out / "ask.txt").read_text(encoding="utf-8").strip()
    chosen = json.loads((out / "config.json").read_text(encoding="utf-8")) if (out / "config.json").exists() else {}
    entry = chosen.get("entry") or llm_models.seat("build", True)
    run = create_run(tiers.store.list_users()[0].id, private=llm_models.ours(llm_models.entry(entry)))
    tiers.games.charge_game(run, 0, lab.GRANT)
    open_ask(run, ask)
    build = tiers.games.create_build(run, kind="build")
    tiers.games.build_started(build)
    tiers.games.move(run, "running", "building")
    seed_vendor(RunState(run).run_dir)
    for name in lab.UNSEEDED:
        (game_dir(RunState(run).run_dir) / name).unlink(missing_ok=True)
    (game_dir(RunState(run).run_dir) / "lib" / "audio.js").write_bytes(subprocess.run(
        ["git", "show", f"{SYNTH}:runtime/vendor/lib/audio.js"], cwd=SRC, capture_output=True, check=True).stdout)
    shutil.copytree(lab.GUIDES, game_dir(RunState(run).run_dir) / "docs" / "guides")
    meta = {"run": run, "build": build, "elapsed": 0, "entry": entry, "usd": 0,
            "n_ctx": chosen.get("n_ctx") or build_steps._n_ctx(entry), "usd_cap": chosen.get("usd_cap"),
            "captures": chosen.get("captures") or [],
            "hours_cap": chosen.get("hours_cap"),
            "reasoning": chosen.get("reasoning"), "max_tokens": chosen.get("max_tokens"),
            "harness": subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True).stdout.strip(),
            "uncommitted": subprocess.run(["git", "status", "--short", "."], cwd=HERE, capture_output=True, text=True).stdout.splitlines()}
    (out / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    tiers.log(f"run {run}: {ask}")
    resume(out)


class Keyed(LLMConnector):
    key = None

    def _payload(self, *args, **kwargs):
        payload = super()._payload(*args, **kwargs)
        if self.key:
            payload["prompt_cache_key"] = self.key
        return payload


def resume(out):
    meta = json.loads((out / "run.json").read_text(encoding="utf-8"))
    workqueue_client._POLL_INTERVAL = RESULT_POLL
    state = RunState(meta["run"])
    conn = Keyed.for_entry(meta["entry"], n_ctx=meta["n_ctx"], job_timeout_seconds=lab.JOB_TIMEOUT)
    prices = (llm_models.entry(meta["entry"]).get("api") or {}).get("usd_per_mtok")
    services = tiers.Services(out)
    services.ensure()
    clock = {"last": time.time()}

    def ask(name, messages, schemas, cap):
        effort = {"reasoning": meta["reasoning"]} if meta.get("reasoning") else {}
        conn.key = f"{meta['run']}-{name}" if prices else None
        result = conn.generate_with_tools(messages, schemas, max_tokens=meta.get("max_tokens") or cap, **effort)
        usage = result.get("usage") or {}
        if prices and usage:
            cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
            meta["usd"] += ((usage.get("prompt_tokens", 0) - cached) * prices["input"] + cached * prices["cached_input"]
                            + usage.get("completion_tokens", 0) * prices["output"]) / 1e6
        return result

    def watch(name):
        now = time.time()
        meta["elapsed"] += now - clock["last"]
        clock["last"] = now
        (out / "run.json").write_text(json.dumps(meta), encoding="utf-8")
        services.ensure()
        while meta.get("captures") and meta["usd"] >= meta["captures"][0]:
            capture(meta["captures"].pop(0))
            (out / "run.json").write_text(json.dumps(meta), encoding="utf-8")
        if meta["usd_cap"] and meta["usd"] >= meta["usd_cap"]:
            raise Over(f"stopped where it stood at ${meta['usd']:.2f} spent")
        if meta["hours_cap"] and meta["elapsed"] >= meta["hours_cap"] * 3600:
            raise Over(f"stopped where it stood at {meta['elapsed'] / 3600:.1f} hours")

    def capture(mark):
        kept = OUTPUT / "studio" / f"{out.name}-usd{mark}"
        shutil.copytree(game_dir(state.run_dir), Path(f"{kept}-wip"), dirs_exist_ok=True)
        served = OUTPUT / "studio" / out.name
        if served.exists():
            shutil.copytree(served, kept, dirs_exist_ok=True)
        tiers.log(f"captured at ${meta['usd']:.2f}: {kept}-wip as it stood, "
                  + (f"{kept} as last served" if served.exists() else "nothing served yet"))

    def serve(tag):
        stage_for_play(state.run_dir, state.run_id)
        kept = OUTPUT / "studio" / (out.name + tag)
        shutil.rmtree(kept, ignore_errors=True)
        shutil.copytree(game_dir(state.run_dir), kept)
        return kept

    line = Line(out, state, meta["build"], ask, meta["n_ctx"], watch, services.restart_runner, serve)
    try:
        line.work_through()
    finally:
        (out / "run.json").write_text(json.dumps(meta), encoding="utf-8")
        services.stop()
    snapshots.take(line.run_dir, "final")
    closed = [m["n"] for m in line.book["milestones"] if m["closed"]]
    turns = sum(len(path.read_text(encoding="utf-8").splitlines()) for path in (out / "turns").glob("*.jsonl"))
    tiers.games.build_finished(line.build, "succeeded" if closed else "failed", steps=turns)
    tiers.games.move(line.run, "succeeded")
    outcome = {"run": line.run, **line.ended, "hours": round(meta["elapsed"] / 3600, 2), "usd": round(meta["usd"], 2),
               "turns": turns, "planned": len(line.book["plan"]), "closed": closed, "tickets": len(line.book["tickets"]),
               "served": str(OUTPUT / "studio" / out.name) if line.book["served"] else None, "as_it_stood": str(serve("-wip"))}
    (out / "outcome.json").write_text(json.dumps(outcome, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tiers.log(f"done: {json.dumps(outcome, ensure_ascii=False)}")


if __name__ == "__main__":
    {"start": start, "resume": resume}[sys.argv[1]](HERE / sys.argv[2])
