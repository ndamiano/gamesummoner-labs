"""A game made by a studio of agents on Flash-Next, a private run on the prod path: a director, three
leads (creative, engineering, ux) and a fresh worker for each ticket. The director calls meetings,
gives leads tickets and accepts or rejects what comes back; a lead answers meetings with propose and
calls deliver. A ticket given to a lead is picked up by a worker, one per lead at a time, which
starts once the lead has answered what it needs to know, knows only the ticket, that answer and the
files, and is gone when it calls finish. Tickets, live workers and an open meeting are kept in
<label>/book.json. Everyone acts through the prod builder's python tool on the one game folder and
may only write what its lead owns (design/<name>/ for the director, creative and ux, everything else
for engineering). Every studio call (tickets, messages, git, meetings, screenshots, wait, end_run) is
a function inside that program, so python is the only tool and one reply can make many calls; a
picture a call took is shown when the program ends. The director and the ux lead can show a screen
to a model that knows nothing about the game (blind_test, look_test), whose answer also comes when
the program ends. Everything anyone is told is a text file in prompts/, each call's description is
prompts/calls/<call>.txt, and the one tool schema is tools.json. A label's folder holds ask.txt and, once started,
run.json, book.json, state/ (each context, saved every turn, so `resume` picks up where a stopped
run was), turns/, messages.jsonl, shots/ and outcome.json. The run stops when the director calls
end_run or after BUDGET seconds of running. Starts the GPU runner itself. Needs run.py up.
A label's config.json may name the llm entry, its n_ctx, its reasoning effort and a usd_cap that ends the run.
usage: studio.py start|resume <label>"""
import base64
import collections
import inspect
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import textwrap
import threading
import time
import traceback
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tier-chain"))
import tiers
from config import llm_models
from db.connection import platform_db
from lib.paths import OUTPUT, SRC
from llm_clients.connector import LLMConnector
from llm_clients.message_builder import MessageBuilder
from maestro.codegen import assets, build_steps, snapshots
from maestro.codegen.build_state import BuildCursor
from maestro.codegen.run import create_run, open_ask
from maestro.codegen.staging import game_dir, seed_vendor, stage_for_play
from maestro.codegen.tools import build_tools
from maestro.services import parse_args
from maestro.state import RunState
from maestro.tool_calls import parse_tool_calls
from PIL import Image
from tools.execution_context import run_scope

DIRECTOR = "director"
LEADS = ("creative", "engineering", "ux")
SEATS = (DIRECTOR, *LEADS)
SAID = {"send_message": ("to", "text"), "tickets": (), "git": ("args",), "wait": (),
        "create_ticket": ("to", "title", "what", "done", "after", "milestone"), "commit_tickets": ("tickets",),
        "accept": ("ticket",),
        "reject": ("ticket", "why"), "meeting": ("about",), "end_run": ("summary",), "propose": ("text",),
        "deliver": ("ticket", "report"), "finish": ("report",), "screenshot": ("js",), "view_image": ("path",),
        "blind_test": ("js", "new_player"), "look_test": ("js",), "mock": ("path",), "close_milestone": ("note",),
        "alert_defect": ("path", "what"), "request_information": ("lead", "question")}
LEAD_PROGRAM = ["send_message", "alert_defect", "request_information", "propose", "deliver", "tickets", "screenshot", "view_image", "git", "wait"]
PROGRAM = {
    DIRECTOR: ["send_message", "meeting", "create_ticket", "commit_tickets", "tickets", "accept", "reject", "screenshot",
               "view_image", "blind_test", "look_test", "git", "wait", "close_milestone", "end_run"],
    "creative": [*LEAD_PROGRAM, "look_test"],
    "engineering": LEAD_PROGRAM,
    "ux": [*LEAD_PROGRAM, "mock", "blind_test", "look_test"],
}
WORKER_PROGRAM = {
    "creative": ["git", "view_image", "finish"],
    "engineering": ["git", "view_image", "finish"],
    "ux": ["git", "screenshot", "view_image", "mock", "finish"],
}
AFTER = ("blind_test", "look_test")
GUIDES = HERE / "prompts" / "guides"
SHARED = ("list_files", "read_file", "write_file", "edit_file", "check_syntax", "play")
OWNED_CALLS = {"generate_media": "creative"}
UNSEEDED = ("world.js", "docs/compose_world.md", "docs/generate_sound.md")
SEEDED = ("three.module.js", "GLTFLoader.js", "BufferGeometryUtils.js")
SCHEMAS = [json.loads((HERE / "tools.json").read_text(encoding="utf-8"))["python"]]
BUDGET = 48 * 3600
MEETING = 20 * 60
WORKER_TURNS = 150
GIT_SECONDS = 60
GIT_CHARS = 12000
CLOSED = ("accepted", "withdrawn")
SHELVED = (*CLOSED, "backlog")
TICK = 15
RETRY = 60
IMAGES = 2
IMAGE_TURNS = 3
BLIND_PAGES = 8
COLD_TOKENS = 6000
GRANT = 1000 * tiers.MICROS_PER_CREDIT
JOB_TIMEOUT = 2 * 3600
PICTURES = {".png", ".webp", ".jpg", ".jpeg"}


def text(name, **slots):
    out = (HERE / "prompts" / f"{name}.txt").read_text(encoding="utf-8").strip()
    for key, value in slots.items():
        out = out.replace("{" + key + "}", str(value))
    return out


def owner(path):
    parts = Path(os.path.normpath(path)).parts
    if parts[:1] == ("data",):
        return "every lead"
    if len(parts) > 1 and parts[0] == "design" and parts[1] in SEATS:
        return parts[1]
    return "engineering"


def owned_tools(tools, who):
    def owned(fn):
        def call(**kw):
            path = str(kw.get("path") or "")
            if owner(path) == "every lead":
                if who not in LEADS:
                    return {"ok": False, "error": text("events/data_is_leads", path=path)}
                if not path.endswith(".json"):
                    return {"ok": False, "error": text("events/data_is_json", path=path)}
            elif owner(path) != who:
                return {"ok": False, "error": text("events/not_yours", path=path, owner=owner(path))}
            return fn(**kw)
        return call

    def refused(name, whose):
        return lambda **_: {"ok": False, "error": text("events/not_your_call", call=name, owner=whose)}

    out = {name: tools[name] for name in SHARED}
    out["write_file"], out["edit_file"] = owned(tools["write_file"]), owned(tools["edit_file"])
    for name, whose in OWNED_CALLS.items():
        out[name] = tools[name] if whose == who else refused(name, whose)
    return out


def commands(argv):
    out = [[]]
    for word in argv:
        if word == "&&":
            out.append([])
        elif out[-1] or word != "git":
            out[-1].append(word)
    return [command for command in out if command]


def shoot(root, js, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        done = subprocess.run([sys.executable, str(HERE.parent / "dev-team" / "shot.py")], capture_output=True,
                              text=True, timeout=120,
                              input=json.dumps({"root": str(root), "js": js, "out": str(out)}),
                              env={**os.environ, "PYTHONPATH": str(SRC)})
        return json.loads(done.stdout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "the page stopped responding and the screenshot was given up on"}
    except ValueError:
        return {"ok": False, "error": "the screenshot could not be taken: " + done.stderr[-400:]}


def is_file(path):
    try:
        return path.is_file()
    except OSError:
        return False


def data_url(path):
    path = Path(path)
    if path.suffix == ".png":
        raw = path.read_bytes()
    else:
        held = io.BytesIO()
        Image.open(path).convert("RGBA").save(held, "PNG")
        raw = held.getvalue()
    return "data:image/png;base64," + base64.b64encode(raw).decode()


def shown(question, image):
    return [{"type": "text", "text": question}, {"type": "image_url", "image_url": {"url": data_url(image)}}]


class Agent:
    def __init__(self, team, name, job=None):
        self.team, self.name, self.job = team, name, job
        self.lead = job["lead"] if job else name
        self.calls = WORKER_PROGRAM[self.lead] if job else PROGRAM[name]
        self.cursor = BuildCursor(build_id=team.build, max_steps=10 ** 9)
        self.inbox, self.waiting, self.told, self.report = [], True, [], None
        self.notices = []
        self.rendering, self.reminded, self.dismissed, self.rest = [], None, False, False
        self.inside, self.shown, self.after = False, [], []
        self.mail = threading.Condition()
        self.tools = {**owned_tools(team.tools, self.lead), **{call: self.spoken(call) for call in self.calls}}
        self.saved = team.out / "state" / f"{name}.json"
        if self.saved.exists():
            state = json.loads(self.saved.read_text(encoding="utf-8"))
            self.cursor = BuildCursor(**state["cursor"])
            self.inbox, self.waiting = state["inbox"], state["waiting"]
            self.notices = state.get("notices") or []
            self.rendering, self.reminded = state["rendering"], state["reminded"]

    def spoken(self, name):
        def call(**kw):
            if name in AFTER:
                self.after.append((name, kw))
                return text("events/after")
            answer, image = getattr(self, name)(kw)
            if image:
                self.shown.append((name, image))
            return answer
        call.__signature__ = inspect.Signature([inspect.Parameter(arg, inspect.Parameter.POSITIONAL_OR_KEYWORD)
                                                for arg in SAID[name]])
        return call

    def save(self):
        self.saved.parent.mkdir(parents=True, exist_ok=True)
        with self.mail:
            state = {"cursor": asdict(self.cursor), "inbox": list(self.inbox), "notices": list(self.notices), "waiting": self.waiting,
                     "rendering": list(self.rendering), "reminded": self.reminded}
        fresh = self.saved.with_suffix(".tmp")
        fresh.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        os.replace(fresh, self.saved)

    def receive(self, body, wakes=True):
        with self.mail:
            (self.inbox if wakes else self.notices).append(body)
            self.mail.notify_all()

    def drain(self):
        got, self.inbox[:], self.notices[:] = "\n\n".join([*self.notices, *self.inbox]), [], []
        return got

    def say(self, body, image=None):
        self.told.append(body)
        history = self.cursor.history
        last = history[-1]
        if image is None and len(history) > 1 and last["role"] == "user" and "image" not in last:
            last["content"] += "\n\n" + body
        else:
            history.append({"role": "user", "content": body,
                            **({"image": str(image), "turn": self.cursor.turn} if image else {})})

    def open(self, mail):
        c = self.cursor
        c.started = True
        hours = BUDGET // 3600
        if self.job:
            parts = [text("system/worker", lead=self.lead)]
            opening = text("task/opening_worker", **self.job, map=self.team.map())
        else:
            parts = [text("system/director", hours=hours) if self.name == DIRECTOR else text(f"system/lead_{self.name}"),
                     text("system/studio", seat=self.name, hours=hours)]
            closed = self.team.book.get("closed") or []
            if self.team.book.get("planned") and not closed:
                opening = text("task/opening_planned", ask=self.team.ask_text, seat=self.name, notes=self.notes(), map=self.team.map())
            elif closed:
                opening = text("task/opening_fresh", ask=self.team.ask_text, seat=self.name, closed=len(closed),
                               next=len(closed) + 1, note=closed[-1]["note"], notes=self.notes(), map=self.team.map())
            elif self.name == DIRECTOR:
                opening = text("task/opening_director", ask=self.team.ask_text, **self.team.book["review"])
            else:
                opening = text("task/opening_lead", ask=self.team.ask_text)
        calls = "\n".join(textwrap.indent(text(f"calls/{call}"), "    ") for call in self.calls)
        c.system = "\n\n".join([*parts, text("system/acting", calls=text("system/calls") + "\n\n" + calls)])
        c.history = [{"role": "user", "content": opening + ("\n\n" + mail if mail else "")}]
        self.told.append(c.history[0]["content"])

    def wake(self):
        with self.mail:
            self.mail.wait_for(lambda: self.inbox or self.dismissed or self.team.over())
            if self.dismissed or self.team.over():
                return False
            got = self.drain()
        if self.team.freshen(self.name):
            self.cursor = BuildCursor(build_id=self.team.build, max_steps=10 ** 9)
            self.reminded = None
        if not self.cursor.started:
            self.open(got)
        else:
            self.say(got)
        self.waiting = False
        return True

    def resting(self):
        return self.waiting is True and self.cursor.started and not self.inbox and not self.rendering

    def recall(self):
        if self.job:
            return text("events/recall_worker", **self.job)
        return text("events/recall", seat=self.name, notes=self.notes())

    def notes(self):
        path = game_dir(self.team.run_dir) / "design" / self.name / "notes.md"
        return path.read_text(encoding="utf-8").strip() if path.exists() else "(nothing written yet)"

    def sendable(self):
        out = []
        for m in self.cursor.history:
            if "image" in m:
                fresh = self.cursor.turn - m["turn"] < IMAGE_TURNS and Path(m["image"]).exists()
                content = shown(m["content"], m["image"]) if fresh else m["content"] + " (no longer shown)"
                m = {"role": m["role"], "content": content}
            out.append(m)
        return out

    def turn(self):
        c, run_dir = self.cursor, self.team.run_dir
        if not c.started:
            self.open("")
        noting = not self.job and self.team.owes(self.name)
        with self.mail:
            got = self.drain()
        if got:
            self.say(got)
        before = c.compacted
        cap = build_steps._infer(run_dir, c, self.ctx).max_tokens
        if c.compacted > before:
            self.say(self.recall())
        sent, told = len(c.history), list(self.told)
        result = self.team.ask(self.name, MessageBuilder(c.system).extend(self.sendable()).build(), SCHEMAS, cap)
        if result.get("error"):
            return self.failed(result["error"])
        usage = result.get("usage") or {}
        if usage.get("prompt_tokens"):
            c.prompt_tokens = usage["prompt_tokens"]
            c.chars_per_token = (len(c.system) + sum(len(json.dumps(m)) for m in c.history)) / c.prompt_tokens
        c.logged = sent
        message = (result.get("choices") or [{}])[0].get("message") or {}
        content = message.get("content") or ""
        calls = [tc for tc in (message.get("tool_calls") or []) if tc.get("function", {}).get("name")]
        calls = calls or parse_tool_calls(content, SCHEMAS)
        c.turn += 1
        reply = {"role": "assistant", "content": content}
        if message.get("reasoning_content"):
            reply["reasoning_content"] = message["reasoning_content"]
        answer = ""
        if not calls:
            c.no_call_streak += 1
            c.history.append(reply)
            if content.strip() and self.team.owed(self.name):
                self.team.proposed(self.name, content.strip())
            elif not (content.strip() and self.team.answered(self.name, content.strip())):
                answer = content.strip()
            if self.job and c.no_call_streak == 1:
                self.say(text("events/worker_stopped", **self.job))
            else:
                self.waiting = True
        else:
            if len(content) > 2000:
                reply["content"] = "[…analysis truncated…]\n" + content[-2000:]
            c.no_call_streak, self.reminded = 0, None
            call = {**calls[0], "id": calls[0].get("id") or f"call_{self.name}_{c.turn}"}
            c.history.append({**reply, "tool_calls": [call]})
            self.call(call)
            self.waiting, self.rest = self.waiting or self.rest, False
            if len(calls) > 1 and not self.waiting and self.report is None:
                self.say(text("events/one_call", n=len(calls) - 1))
        if self.waiting is True and not self.job:
            self.team.brief(self.name, answer)
            self.team.answered(self.name, "")
        self.told = []
        self.team.record(self.name, c.turn, usage, told, c.history[sent:])
        if noting:
            self.waiting = True
            self.team.noted(self.name)

    def failed(self, error):
        tiers.log(f"{self.name}: the turn failed: {error}")
        if any(marker in error for marker in build_steps._PROMPT_REFUSED):
            self.cursor.prompt_tokens = self.ctx
        elif "compute budget" in error:
            self.team.end("harness", error)
        else:
            self.team.stop.wait(RETRY)

    def call(self, tc):
        c, name = self.cursor, tc["function"]["name"]
        if name != "python":
            return c.history.append({"role": "tool", "tool_call_id": tc["id"], "content": text("events/no_tool", call=name)})
        draws = self.lead == "creative"
        self.inside, self.shown, self.after = True, [], []
        with self.team.lock:
            before = self.team.renders() if draws else set()
            build_steps._apply(self.tools, c, tc, self.team.run_dir)
            asked = self.team.renders() - before if draws else set()
        self.inside = False
        if asked:
            self.rendering, self.waiting = sorted(asked), True
        for name, args in self.after:
            answer, image = getattr(self, name)(args)
            self.say(answer)
            self.shown.append((name, image))
        for name, image in self.shown:
            if image:
                self.say(f"What {name} shows:", image=image)

    def git(self, args):
        try:
            argv = shlex.split(str(args.get("args") or ""))
        except ValueError as error:
            return f"git could not read that: {error}", None
        out = self.team.git(self.name, commands(argv))
        if len(out) > GIT_CHARS:
            out = out[:GIT_CHARS] + f"\n[{len(out) - GIT_CHARS} more characters not shown; narrow the command]"
        return out, None

    def send_message(self, args):
        to, body = args.get("to"), str(args.get("text") or "").strip()
        mine = [name for name, worker in list(self.team.workers.items()) if worker.job["lead"] == self.name]
        if to not in (*SEATS, *mine) or to == self.name:
            others = ", ".join(s for s in (*SEATS, *mine) if s != self.name)
            return f"There is nobody called {to!r} to send to. The others are {others}.", None
        if not body:
            return "The message had no text, so nothing was sent.", None
        if self.name in LEADS and to in LEADS:
            self.team.post(self.name, DIRECTOR, f"Message from {self.name}, written to {to}:\n{body}")
            return text("events/message_redirected", to=to), None
        self.team.post(self.name, to, f"Message from {self.name}:\n{body}")
        return f"Sent to {to}.", None

    def alert_defect(self, args):
        path, what = str(args.get("path") or "").strip(), str(args.get("what") or "").strip()
        if not path or not what:
            return "A defect needs the file it is in and what you saw. Nothing was sent.", None
        self.team.append("defects.jsonl", {"at": time.time(), "from": self.name, "path": path, "what": what})
        self.team.post(self.name, DIRECTOR, text("events/defect", lead=self.name, path=path, owner=owner(path), what=what))
        return "The director has it.", None

    def request_information(self, args):
        return self.team.question(self.name, args.get("lead"), str(args.get("question") or "").strip()), None

    def meeting(self, args):
        about = str(args.get("about") or "").strip()
        if not about:
            return "The meeting had no question, so it was not called.", None
        refused = self.team.meet(about)
        self.rest = not refused
        return refused or text("events/meeting_called"), None

    def propose(self, args):
        body = str(args.get("text") or "").strip()
        if not body:
            return "The proposal had no text, so nothing was sent.", None
        return self.team.proposed(self.name, body), None

    def create_ticket(self, args):
        return self.team.create(args), None

    def commit_tickets(self, args):
        answer, planned = self.team.take_on(args.get("tickets"))
        self.rest = self.rest or planned
        return answer, None

    def tickets(self, args):
        return self.team.listing(), None

    def wait(self, args):
        self.rest = True
        return text("events/waiting"), None

    def deliver(self, args):
        return self.team.move(self.name, args.get("ticket"), "ready", str(args.get("report") or "").strip()), None

    def accept(self, args):
        return self.team.move(self.name, args.get("ticket"), "accepted", ""), None

    def reject(self, args):
        return self.team.move(self.name, args.get("ticket"), "rejected", str(args.get("why") or "").strip()), None

    def finish(self, args):
        self.report = str(args.get("report") or "").strip() or "(the worker finished without a report)"
        return "Reported.", None

    def screenshot(self, args):
        taken = len(list((self.team.out / "shots").glob(f"{self.name}-{self.cursor.turn:04d}-*.png")))
        out = self.team.out / "shots" / f"{self.name}-{self.cursor.turn:04d}-{taken}.png"
        if self.inside:
            found = shoot(game_dir(self.team.run_dir), str(args.get("js") or ""), out)
        else:
            with self.team.lock:
                found = shoot(game_dir(self.team.run_dir), str(args.get("js") or ""), out)
        if not found.pop("ok"):
            return found["error"], None
        return json.dumps(found, ensure_ascii=False), out if out.exists() else None

    def cold(self, who, messages):
        result = self.team.ask(who, messages, [], COLD_TOKENS)
        answer = ((result.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        return answer.strip(), result.get("error") or "the reply was empty"

    def blind_test(self, args):
        found, image = self.screenshot(args)
        if image is None:
            return found, None
        kept = self.team.out / f"blind-{self.name}.json"
        pages = [] if args.get("new_player") or not kept.exists() else json.loads(kept.read_text(encoding="utf-8"))
        pages = pages[-(BLIND_PAGES - 1):] + [{"image": str(image)}]
        question, messages = text("events/blind_question"), []
        for i, page in enumerate(pages):
            if i >= len(pages) - IMAGES and Path(page["image"]).exists():
                content = shown(question, page["image"])
            else:
                content = question + " (no longer shown)"
            messages.append({"role": "user", "content": content})
            if "answer" in page:
                messages.append({"role": "assistant", "content": page["answer"]})
        answer, error = self.cold("blind", messages)
        if not answer:
            return text("events/blind_failed", error=error), image
        pages[-1]["answer"] = answer
        kept.write_text(json.dumps(pages, indent=1, ensure_ascii=False), encoding="utf-8")
        self.team.append("blind.jsonl", {"at": time.time(), "by": self.name, "turn": self.cursor.turn,
                                         "js": args.get("js") or "", "new_player": bool(args.get("new_player")),
                                         "image": str(image), "answer": answer})
        return text("events/blind_answer", question=question, answer=answer, pages=len(pages)), image

    def look_test(self, args):
        found, image = self.screenshot(args)
        if image is None:
            return found, None
        question = text("events/look_question")
        answer, error = self.cold("look", [{"role": "user", "content": shown(question, image)}])
        if not answer:
            return text("events/blind_failed", error=error), image
        self.team.append("look.jsonl", {"at": time.time(), "by": self.name, "turn": self.cursor.turn,
                                        "js": args.get("js") or "", "image": str(image), "answer": answer})
        return text("events/look_answer", question=question, answer=answer), image

    def view_image(self, args):
        root = game_dir(self.team.run_dir).resolve()
        path = (root / str(args.get("path") or "")).resolve()
        if root not in path.parents or not is_file(path) or path.suffix.lower() not in PICTURES:
            return f"There is no image at {args.get('path')!r} in the project.", None
        try:
            with Image.open(path) as im:
                return f"{args['path']} is {im.width} by {im.height}.", path
        except OSError:
            return f"{args['path']} is not a readable image: its bytes are not {path.suffix.lower()[1:]} data.", None

    def mock(self, args):
        root, named = game_dir(self.team.run_dir).resolve(), str(args.get("path") or "")
        page = (root / named).resolve()
        if root not in page.parents or not is_file(page) or page.suffix.lower() != ".html":
            return text("events/mock_missing", path=named), None
        if owner(named) != self.lead:
            return text("events/not_yours", path=named, owner=owner(named)), None
        out = page.with_suffix(".png")
        try:
            done = subprocess.run([sys.executable, str(HERE / "mock.py")], capture_output=True, text=True, timeout=60,
                                  input=json.dumps({"root": str(root), "path": str(page.relative_to(root)), "out": str(out)}),
                                  env={**os.environ, "PYTHONPATH": str(SRC)})
            found = json.loads(done.stdout)
        except (subprocess.TimeoutExpired, ValueError):
            found = {"ok": False, "error": "the page did not finish loading"}
        if not found["ok"]:
            return text("events/mock_failed", path=named, error=found["error"]), None
        return text("events/mock_saved", path=named, picture=str(out.relative_to(root)),
                    errors="; ".join(found["errors"]) or "none"), out

    def close_milestone(self, args):
        refused = self.team.close(str(args.get("note") or "").strip())
        self.rest = not refused
        return refused or text("events/milestone_closing"), None

    def end_run(self, args):
        self.team.end(self.name, str(args.get("summary") or ""))
        return "The run is over.", None

    def spent(self):
        return self.job and (self.dismissed or self.cursor.turn >= WORKER_TURNS
                             or (self.waiting is True and self.cursor.started and not self.rendering))

    def run(self):
        self.ctx = self.team.ctx
        with run_scope(self.team.run, self.team.build):
            while not self.team.over() and self.report is None and not self.spent():
                try:
                    if self.waiting and not self.wake():
                        continue
                    self.turn()
                    self.save()
                except Exception:
                    tiers.log(f"{self.name}: the turn raised:\n{traceback.format_exc()}")
                    self.team.stop.wait(RETRY)
        if self.job and not self.team.over():
            self.team.left(self)


class Team:
    def __init__(self, out, state, build, ask, ctx):
        self.out, self.run, self.run_dir, self.build = out, state.run_id, state.run_dir, build
        self.ask, self.ctx = ask, ctx
        self.ask_text = (out / "ask.txt").read_text(encoding="utf-8").strip()
        self.lock, self.writing, self.stop = threading.RLock(), threading.Lock(), threading.Event()
        self.booking = threading.RLock()
        self.ended, self.elapsed, self.threads = None, 0, []
        self.tools = build_tools(state, build)
        kept = out / "book.json"
        self.book = json.loads(kept.read_text(encoding="utf-8")) if kept.exists() else {
            "tickets": [], "workers": {}, "queued": [], "meeting": None, "hired": 0, "premise": "wanted", "early": [], "review": None,
            "questions": []}
        self.seats = {name: Agent(self, name) for name in SEATS}
        self.workers = {name: Agent(self, name, job) for name, job in self.book["workers"].items()}

    def keep(self):
        fresh = self.out / "book.tmp"
        fresh.write_text(json.dumps(self.book, indent=1, ensure_ascii=False), encoding="utf-8")
        os.replace(fresh, self.out / "book.json")

    def over(self):
        return self.stop.is_set()

    def end(self, by, summary):
        if self.ended is None:
            self.ended = {"by": by, "summary": summary}
            tiers.log(f"ended by {by}: {summary}")
        self.halt()

    def halt(self):
        self.stop.set()
        for agent in [*self.seats.values(), *self.workers.values()]:
            with agent.mail:
                agent.mail.notify_all()

    def post(self, sender, to, body, wakes=True):
        self.append("messages.jsonl", {"at": time.time(), "from": sender, "to": to, "text": body})
        tiers.log(f"{sender} -> {to}: {body}")
        with self.booking:
            if to == DIRECTOR and (self.book["meeting"] or self.book["premise"] != "settled" or self.book.get("closing")):
                (self.book["meeting"] or self.book.get("closing") or {"mail": self.book["early"]})["mail"].append(body)
                return self.keep()
        if to == DIRECTOR:
            clock = text("events/clock", hours=f"{self.elapsed / 3600:.1f}", budget=BUDGET // 3600)
            body = "\n\n".join(part for part in (body, clock) if part)
        agent = self.seats.get(to) or self.workers.get(to)
        if agent:
            agent.receive(body, wakes)

    def git(self, who, commands):
        env = {**os.environ, "GIT_DIR": str(Path(self.run_dir) / snapshots.REPO_DIR),
               "GIT_WORK_TREE": str(game_dir(self.run_dir)), "GIT_PAGER": "cat", "GIT_EDITOR": "true",
               "GIT_TERMINAL_PROMPT": "0", "GIT_AUTHOR_NAME": who, "GIT_COMMITTER_NAME": who,
               "GIT_AUTHOR_EMAIL": f"{who}@studio", "GIT_COMMITTER_EMAIL": f"{who}@studio"}
        said = []
        with self.lock:
            if not (Path(env["GIT_DIR"]) / "HEAD").exists():
                subprocess.run(["git", "init", "--quiet"], env=env, capture_output=True)
            for command in commands:
                try:
                    done = subprocess.run(["git", *command], cwd=game_dir(self.run_dir), env=env, capture_output=True,
                                          text=True, errors="replace", timeout=GIT_SECONDS, stdin=subprocess.DEVNULL)
                except subprocess.TimeoutExpired:
                    return f"git did not finish in {GIT_SECONDS} seconds and was stopped."
                said.append((done.stdout + done.stderr).strip() or f"git exited {done.returncode} with no output.")
                if done.returncode:
                    break
        return "\n".join(said)

    def commit(self, who, message):
        self.git(who, [["add", "--all"], ["commit", "--quiet", "-m", message]])

    def map(self):
        files = self.tools["list_files"]()["files"]
        pictures = collections.Counter(str(Path(f["path"]).parent) for f in files if Path(f["path"]).suffix.lower() in PICTURES)
        rows = [f"{f['path']}  {f['bytes']}" for f in files
                if Path(f["path"]).suffix.lower() not in PICTURES and f["path"] not in SEEDED and not f["path"].startswith("lib/")]
        rows += [f"{folder}/  {count} pictures" for folder, count in sorted(pictures.items())]
        status = [line for line in self.git("harness", [["status", "--short"]]).splitlines()
                  if line[3:].strip('"') not in SEEDED and not line[3:].startswith(("lib/", "docs/"))]
        return text("events/worker_map", files="\n".join(rows) or "(nothing yet)",
                    log=self.git("harness", [["log", "--oneline", "-8"]]), status="\n".join(status) or "(nothing)")

    def ticket(self, tid):
        return next((t for t in self.book["tickets"] if t["id"] == str(tid or "").strip().upper()), None)

    def listing(self):
        with self.booking:
            rows = [f"{t['id']} [{t['status']}] milestone {t['milestone']}, {t['lead']}: {t['title']}"
                    + (f" (after {', '.join(t['after'])})" if t["after"] else "") for t in self.book["tickets"]]
        return "\n".join(rows) or "There are no tickets yet."

    def give(self, t):
        t["status"] = "given"
        self.post("harness", t["lead"], text("events/ticket_given", **t))
        self.hire(t)

    def create(self, args):
        after = args.get("after") or []
        to, after = args.get("to"), [str(a).strip().upper() for a in ([after] if isinstance(after, str) else after)]
        need = {k: str(args.get(k) or "").strip() for k in ("title", "what", "done")}
        if to not in LEADS:
            return f"There is no lead called {to!r}. The leads are {', '.join(LEADS)}."
        if self.turning():
            return text("events/milestone_closing")
        if not all(need.values()):
            missing = ", ".join(key for key, value in need.items() if not value)
            return (f"This ticket had no {missing}. A ticket needs a title, what (what is wanted) and done (how you "
                    "will know it is finished), each its own argument. Nothing was made.")
        with self.booking:
            unknown = [a for a in after if not self.ticket(a)]
            if unknown:
                return f"There is no ticket {', '.join(unknown)}, so nothing was made. {self.listing()}"
            milestone = int(args.get("milestone") or len(self.book.get("closed") or []) + 1)
            t = {"id": f"T{len(self.book['tickets']) + 1}", "lead": to, **need, "after": after, "milestone": milestone,
                 "status": "backlog", "at": round(self.elapsed), "report": "", "sent_back": 0}
            self.book["tickets"].append(t)
            self.keep()
        tiers.log(f"ticket {t['id']} for {to}, milestone {milestone}: {t['title']} [backlog]")
        return f"Ticket {t['id']} is in the backlog for milestone {milestone}."

    def take_on(self, ids):
        ids = [str(i).strip().upper() for i in ([ids] if isinstance(ids, str) else ids or [])]
        with self.booking:
            if self.book.get("closing"):
                return text("events/milestone_closing"), False
            wrong = [i for i in ids if not self.ticket(i) or self.ticket(i)["status"] != "backlog"]
            if wrong or not ids:
                return f"Nothing was committed. Not in the backlog: {', '.join(wrong) or 'no tickets were named'}. {self.listing()}", False
            planned = not self.book.get("planned")
            if planned:
                self.book["planned"], self.book["fresh"] = True, list(SEATS)
            chosen = [self.ticket(i) for i in ids]
            for t in chosen:
                t["status"], t["at"] = "held", round(self.elapsed)
                for lead in LEADS:
                    if lead != t["lead"]:
                        self.post("harness", lead, text("events/ticket_created", **t), wakes=False)
            stuck = [f"{t['id']} (after {', '.join(a for a in t['after'] if self.ticket(a)['status'] == 'backlog')})"
                     for t in chosen if any(self.ticket(a)["status"] == "backlog" for a in t["after"])]
            self.release()
            self.keep()
        tiers.log(f"committed {', '.join(ids)}" + (", and planning is over; every seat starts fresh" if planned else ""))
        return "\n\n".join(filter(None, [text("events/committed", ids=", ".join(ids)),
                                         stuck and text("events/commit_waits", stuck="; ".join(stuck)),
                                         planned and text("events/planning_over")])), planned

    def move(self, who, tid, status, note, worker=None):
        with self.booking:
            t = self.ticket(tid)
            if not t or (who != DIRECTOR and t["lead"] != who):
                return f"There is no ticket {tid!r} of yours. {self.listing()}"
            if status == "ready":
                if t["status"] not in ("given", "working", "rejected"):
                    return f"Ticket {t['id']} is {t['status']}, so it cannot be called ready."
                if not note:
                    return "Say what was made, where it is, and how you checked it. Nothing was sent."
                t["status"], t["report"] = "ready", note
                t["asked"] = all(other["status"] in SHELVED for other in self.book["tickets"] if other is not t)
                stopped = self.dismiss(t)
                ready = text("events/ticket_ready_worker" if worker else "events/ticket_ready", **t)
                self.post("harness", DIRECTOR, ready + ("\n\n" + text("events/milestone_last") if t["asked"] else ""))
                answer = f"The director has been told ticket {t['id']} is ready."
                if stopped:
                    answer += " " + text("events/deliver_stopped_worker", id=t["id"])
            elif status == "rejected" and t["status"] in ("given", "held", "working", "backlog"):
                if not note:
                    return "Say why. Nothing was withdrawn."
                shelved = t["status"] == "backlog"
                t["status"], t["closed"] = "withdrawn", round(self.elapsed)
                self.dismiss(t)
                self.book["queued"] = [q for q in self.book["queued"] if q["ticket"] != t["id"]]
                if not shelved:
                    self.post("harness", t["lead"], text("events/ticket_withdrawn", **t, why=note), wakes=False)
                self.release()
                answer = f"Ticket {t['id']} is withdrawn." + self.settled(who, t)
            elif t["status"] != "ready":
                if status == "accepted" and t["status"] in ("given", "working", "rejected"):
                    self.post("harness", t["lead"], text("events/accept_wanted", **t))
                    return f"Ticket {t['id']} is {t['status']}; its lead has not delivered it, and has been told you want to accept it."
                return f"Ticket {t['id']} is {t['status']}; its lead has not delivered it."
            elif status == "rejected":
                if not note:
                    return "Say what you saw. Nothing was sent back."
                t["status"], t["sent_back"] = "rejected", t["sent_back"] + 1
                self.post("harness", t["lead"], text("events/ticket_rejected", **t, why=note))
                self.hire(t, note)
                answer = f"Ticket {t['id']} is back with {t['lead']}."
            else:
                t["status"], t["closed"] = "accepted", round(self.elapsed)
                self.dismiss(t)
                self.post("harness", t["lead"], text("events/ticket_accepted", **t), wakes=False)
                self.release()
                answer = f"Ticket {t['id']} is accepted." + self.settled(who, t)
            self.keep()
        tiers.log(f"ticket {t['id']} {t['status']}")
        if t["status"] in ("ready", "accepted"):
            self.commit(worker or who, f"{t['id']} {t['status']}: {t['title']}")
        return answer

    def settled(self, who, t):
        if who != DIRECTOR or t.get("asked") or any(o["status"] not in SHELVED for o in self.book["tickets"]):
            return ""
        return "\n\n" + text("events/milestone_question")

    def turning(self):
        return bool(self.book.get("closing")) or DIRECTOR in (self.book.get("fresh") or [])

    def close(self, note):
        with self.booking:
            still = [t["id"] for t in self.book["tickets"] if t["status"] not in SHELVED]
            if not note:
                return "Say what the next milestone needs to know. Nothing was closed."
            if still or self.book["meeting"] or self.turning():
                return text("events/milestone_open", open=", ".join(still) or "none, but a meeting or a close is under way")
            self.book["closed"] = [*(self.book.get("closed") or []), {"note": note, "at": round(self.elapsed)}]
            self.book["closing"], self.book["fresh"] = {"at": time.time(), "owed": list(LEADS), "mail": []}, [DIRECTOR]
            self.keep()
            tiers.log(f"milestone {len(self.book['closed'])} closed: {note}")
            for lead in LEADS:
                self.post("harness", lead, text("events/milestone_closed", seat=lead))
        return None

    def owes(self, lead):
        with self.booking:
            return lead in (self.book.get("closing") or {"owed": []})["owed"]

    def noted(self, lead):
        with self.booking:
            closing = self.book.get("closing")
            if not closing or lead not in closing["owed"]:
                return
            closing["owed"].remove(lead)
            self.book["fresh"].append(lead)
            if closing["owed"]:
                return self.keep()
            self.book["closing"] = None
            self.keep()
        tiers.log(f"milestone {len(self.book['closed']) + 1} starts; every seat starts fresh")
        self.post("harness", DIRECTOR, "\n\n".join([text("events/milestone_next", next=len(self.book["closed"]) + 1), *closing["mail"]]))

    def closing(self):
        with self.booking:
            closing = self.book.get("closing")
            late = closing and time.time() - closing["at"] > MEETING
            owed = list(closing["owed"]) if late else []
        for lead in owed:
            self.seats[lead].waiting = True
            self.noted(lead)
        return bool(closing)

    def freshen(self, name):
        with self.booking:
            fresh = self.book.get("fresh") or []
            if name not in fresh:
                return False
            fresh.remove(name)
            self.keep()
        return True

    def release(self):
        for held in self.book["tickets"]:
            if held["status"] == "held" and all(self.ticket(a)["status"] in CLOSED for a in held["after"]):
                self.give(held)

    def dismiss(self, t):
        stopped = [worker for worker in self.workers.values() if worker.job["id"] == t["id"]]
        for worker in stopped:
            worker.dismissed = True
            with worker.mail:
                worker.mail.notify_all()
        return stopped

    def busy(self, lead):
        with self.booking:
            return any(job["lead"] == lead for job in self.book["workers"].values())

    def hire(self, t, back=""):
        lead = t["lead"]
        with self.booking:
            if t["status"] in ("ready", *CLOSED):
                return
            if self.busy(lead):
                self.book["queued"] = [q for q in self.book["queued"] if q["ticket"] != t["id"]] + [
                    {"lead": lead, "ticket": t["id"], "back": back}]
                return self.keep()
            self.book["hired"] += 1
            name = f"{lead}-{t['id']}-{self.book['hired']}"
            job = {"lead": lead, "id": t["id"], "title": t["title"], "what": t["what"], "done": t["done"],
                   "back": back and "\n\n" + text("events/sent_back", why=back)}
            self.book["workers"][name], t["status"] = job, "working"
            self.keep()
            worker = self.workers[name] = Agent(self, name, job)
            self.post(name, lead, f"Message from {name}:\n" + text("events/worker_asks", **job))
        tiers.log(f"{name} picked up ticket {t['id']}")
        self.start(worker)

    def drain(self):
        with self.booking:
            self.book["queued"] = [q for q in self.book["queued"]
                                   if self.ticket(q["ticket"])["status"] not in ("ready", *CLOSED)]
            free = [next((q for q in self.book["queued"] if q["lead"] == lead), None)
                    for lead in LEADS if not self.busy(lead)]
            for ask in filter(None, free):
                self.book["queued"].remove(ask)
                self.hire(self.ticket(ask["ticket"]), ask["back"])
            self.keep()

    def brief(self, lead, body):
        with self.booking:
            if self.seats[lead].inbox:
                return
            fresh = [w for w in self.workers.values() if w.job["lead"] == lead and not w.cursor.started and not w.inbox]
        for worker in fresh:
            self.post(lead, worker.name, f"Message from {lead}:\n{body}" if body else text("events/lead_silent"))

    def left(self, worker):
        job = worker.job
        with self.booking:
            self.book["workers"].pop(worker.name, None)
            self.workers.pop(worker.name, None)
            self.keep()
        self.append("workers.jsonl", {"at": time.time(), "name": worker.name, **job, "turns": worker.cursor.turn,
                                      "report": worker.report})
        if worker.dismissed:
            tiers.log(f"{worker.name} ended, its ticket was handed in")
        elif worker.report is None:
            self.post(worker.name, job["lead"], text("events/worker_spent", **job, turns=worker.cursor.turn))
        else:
            self.move(job["lead"], job["id"], "ready", worker.report, worker=worker.name)
            self.post(worker.name, job["lead"], text("events/worker_report", **job, report=worker.report), wakes=False)
        self.drain()

    def meet(self, about, premise=None):
        asked = [lead for lead in LEADS if not premise or lead != "creative"]
        with self.booking:
            if self.book["meeting"]:
                return "A meeting is already open."
            if self.turning() and not premise:
                return text("events/milestone_closing")
            self.book["meeting"] = {"about": about, "asked": asked, "premise": premise, "answers": {},
                                    "mail": self.book["early"] if premise else [], "at": time.time()}
            self.keep()
        self.append("meetings.jsonl", {"at": time.time(), "about": about})
        for lead in asked:
            if premise:
                self.post("harness", lead, text("task/premise_review", premise=premise))
            else:
                self.post(DIRECTOR, lead, text("events/meeting", about=about))
        return None

    def premise(self):
        stage = self.book["premise"]
        if stage == "settled" or stage == "writing" and not self.seats["creative"].resting():
            return False
        path = game_dir(self.run_dir) / "design" / "creative" / "premise.md"
        written = path.read_text(encoding="utf-8").strip() if path.exists() else ""
        if written:
            self.meet("the premise", premise=written)
        else:
            self.post("harness", "creative", text("task/premise" if stage == "wanted" else "events/premise_missing"))
        with self.booking:
            self.book["premise"] = "settled" if written else "writing"
            self.keep()
        return True

    def question(self, asker, lead, question):
        if lead not in LEADS or lead == asker:
            return f"There is no other lead called {lead!r}. The leads are {', '.join(LEADS)}."
        if not question:
            return "There was no question, so nothing was asked."
        with self.booking:
            waiting = [q for q in self.book["questions"] if q["to"] == lead]
            self.book["questions"].append({"from": asker, "to": lead, "question": question})
            self.keep()
        if not waiting:
            self.post(asker, lead, text("events/question", lead=asker, question=question))
        return f"Asked {lead}. The answer comes back to you."

    def answered(self, lead, answer):
        with self.booking:
            mine = [q for q in self.book["questions"] if q["to"] == lead]
            if not mine:
                return False
            self.book["questions"].remove(mine[0])
            self.keep()
        q = mine[0]
        self.append("questions.jsonl", {"at": time.time(), **q, "answer": answer})
        self.post(lead, q["from"], text("events/answer", lead=lead, answer=answer) if answer
                  else text("events/unanswered", lead=lead, question=q["question"]))
        if mine[1:]:
            self.post(mine[1]["from"], lead, text("events/question", lead=mine[1]["from"], question=mine[1]["question"]))
        return True

    def owed(self, lead):
        meeting = self.book["meeting"]
        return bool(meeting) and lead in meeting["asked"] and lead not in meeting["answers"]

    def proposed(self, lead, body):
        with self.booking:
            meeting = self.book["meeting"]
            if not meeting or lead in meeting["answers"] or lead not in meeting["asked"]:
                self.append("proposals.jsonl", {"at": time.time(), "lead": lead, "text": body})
                self.post(lead, DIRECTOR, text("events/proposal", lead=lead, text=body))
                return "The director has your proposal."
            meeting["answers"][lead] = body
            self.keep()
            if len(meeting["answers"]) == len(meeting["asked"]):
                self.adjourn()
        return "Your answer is in the meeting."

    def adjourn(self):
        with self.booking:
            meeting, self.book["meeting"] = self.book["meeting"], None
            self.keep()
        answers = "\n\n".join(f"{lead}:\n{meeting['answers'].get(lead, '(no answer)')}" for lead in meeting["asked"])
        self.append("meetings.jsonl", {"at": time.time(), "about": meeting["about"], "answers": meeting["answers"]})
        if meeting["premise"]:
            with self.booking:
                self.book["review"] = {"premise": meeting["premise"], "answers": answers}
                self.keep()
            return self.post("harness", DIRECTOR, "\n\n".join(meeting["mail"]))
        told = text("events/meeting_answers", answers=answers)
        for lead in LEADS:
            self.post("harness", lead, told)
        self.post("harness", DIRECTOR, "\n\n".join([told, *meeting["mail"]]))

    def record(self, name, turn, usage, told, added):
        self.append(f"turns/{name}.jsonl", {"at": time.time(), "turn": turn, "usage": usage, "told": told, "added": added})
        calls = [tc["function"]["name"] for m in added for tc in m.get("tool_calls") or []]
        tiers.log(f"{name} turn {turn}: {', '.join(calls) or 'no call'}")

    def append(self, name, row):
        path = self.out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.writing, path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def renders(self):
        with platform_db() as conn:
            rows = conn.execute("SELECT metadata FROM jobs WHERE game_id = ? AND batch_id IS NOT NULL "
                                "AND finalized_at IS NULL", (self.run,)).fetchall()
        return {json.loads(row["metadata"])["asset_id"] for row in rows}

    def piece(self, name, e):
        if e and e.get("refused"):
            return f"{name} was refused: {e['refused']}"
        if not e or not assets.landed(self.run, e):
            return f"{name} did not render"
        return f"{name} at {e['file']}" + (f" (flagged: {e['defect']})" if e.get("defect") else "")

    def art(self):
        live = self.renders()
        entries = {e["id"]: e for e in assets.read_manifest(self.run_dir)}
        for agent in [*self.seats.values(), *list(self.workers.values())]:
            if agent.rendering and not live & set(agent.rendering):
                lines = "\n".join(self.piece(i, entries.get(i)) for i in agent.rendering)
                agent.rendering = []
                self.post("harness", agent.name, text("events/art_landed", lines=lines))
        return bool(live)

    def held(self, name):
        with self.booking:
            tickets = self.book["tickets"]
            if name == DIRECTOR:
                rows = [t for t in tickets if t["status"] == "ready"]
            else:
                taken = {job["id"] for job in self.book["workers"].values()} | {q["ticket"] for q in self.book["queued"]}
                rows = [t for t in tickets if t["lead"] == name and t["status"] in ("given", "working", "rejected")
                        and t["id"] not in taken]
        return "\n".join(f"{t['id']} [{t['status']}] {t['title']}" for t in rows)

    def tick(self):
        rendering = self.art()
        self.drain()
        if self.closing():
            return True
        with self.booking:
            meeting, working = self.book["meeting"], bool(self.book["workers"])
            if meeting and time.time() - meeting["at"] > MEETING:
                self.adjourn()
                return True
        for seat in self.seats.values():
            lines = seat.resting() and self.held(seat.name)
            if lines and lines != seat.reminded:
                seat.reminded = lines
                self.post("harness", seat.name, text("events/still_yours", lines=lines))
        if meeting or working or rendering:
            return True
        if all(seat.waiting and not seat.inbox for seat in self.seats.values()):
            self.post("harness", DIRECTOR, text("events/all_waiting"))
            return True
        return False

    def start(self, agent):
        thread = threading.Thread(target=agent.run, name=agent.name)
        self.threads.append(thread)
        thread.start()

    def work(self, watch=lambda: None):
        for agent in [*self.seats.values(), *self.workers.values()]:
            self.start(agent)
        try:
            while not self.stop.wait(TICK):
                self.premise()
                watch()
        finally:
            self.halt()
            for thread in list(self.threads):
                thread.join()
            for agent in [*self.seats.values(), *self.workers.values()]:
                agent.save()


def start(out):
    ask = (out / "ask.txt").read_text(encoding="utf-8").strip()
    chosen = json.loads((out / "config.json").read_text(encoding="utf-8")) if (out / "config.json").exists() else {}
    entry = chosen.get("entry") or llm_models.seat("build", True)
    run = create_run(tiers.store.list_users()[0].id, private=llm_models.ours(llm_models.entry(entry)))
    tiers.games.charge_game(run, 0, GRANT)
    open_ask(run, ask)
    build = tiers.games.create_build(run, kind="build")
    tiers.games.build_started(build)
    tiers.games.move(run, "running", "building")
    seed_vendor(RunState(run).run_dir)
    for name in UNSEEDED:
        (game_dir(RunState(run).run_dir) / name).unlink(missing_ok=True)
    shutil.copytree(GUIDES, game_dir(RunState(run).run_dir) / "docs" / "guides")
    meta = {"run": run, "build": build, "elapsed": 0, "entry": entry, "usd": 0,
            "n_ctx": chosen.get("n_ctx") or build_steps._n_ctx(entry), "usd_cap": chosen.get("usd_cap"),
            "reasoning": chosen.get("reasoning")}
    (out / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    tiers.log(f"run {run}: {ask}")
    resume(out)


def resume(out):
    meta = json.loads((out / "run.json").read_text(encoding="utf-8"))
    state = RunState(meta["run"])
    conn = LLMConnector.for_entry(meta["entry"], n_ctx=meta["n_ctx"], job_timeout_seconds=JOB_TIMEOUT)
    prices = (llm_models.entry(meta["entry"]).get("api") or {}).get("usd_per_mtok")
    billing = threading.Lock()

    def ask(name, messages, schemas, cap):
        effort = {"reasoning": meta["reasoning"]} if meta.get("reasoning") else {}
        result = conn.generate_with_tools(messages, schemas, max_tokens=cap, **effort)
        usage = result.get("usage") or {}
        if prices and usage:
            cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
            with billing:
                meta["usd"] += ((usage.get("prompt_tokens", 0) - cached) * prices["input"]
                                + cached * prices["cached_input"]
                                + usage.get("completion_tokens", 0) * prices["output"]) / 1e6
        return result

    team = Team(out, state, meta["build"], ctx=meta["n_ctx"], ask=ask)
    team.elapsed = meta["elapsed"]
    services = tiers.Services(out)
    services.ensure()
    clock = {"last": time.time(), "since": time.time(), "hour": int(meta["elapsed"] // 3600)}

    def watch():
        now = time.time()
        meta["elapsed"] += now - clock["last"]
        clock["last"] = now
        team.elapsed = meta["elapsed"]
        if meta["elapsed"] >= BUDGET:
            return team.end("budget", f"stopped where it stood after {BUDGET // 3600} hours")
        if meta["usd_cap"] and meta["usd"] >= meta["usd_cap"]:
            return team.end("budget", f"stopped where it stood at ${meta['usd']:.2f} spent")
        services.ensure()
        if not team.tick() and now - max(tiers.last_activity(team.run), clock["since"]) > tiers.STALL:
            tiers.log("no job for a while with someone mid-turn, restarting the GPU runner")
            clock["since"] = now
            services.restart_runner()
        if meta["elapsed"] // 3600 > clock["hour"]:
            clock["hour"] = int(meta["elapsed"] // 3600)
            label = f"hour {clock['hour']}"
            tiers.log(f"{label}: snapshot {snapshots.take(team.run_dir, label)}")
        (out / "run.json").write_text(json.dumps(meta), encoding="utf-8")

    try:
        team.work(watch)
    finally:
        (out / "run.json").write_text(json.dumps(meta), encoding="utf-8")
        services.stop()
    if team.ended is None:
        return tiers.log(f"stopped by hand at {meta['elapsed'] / 3600:.1f} hours; `resume` carries on")
    turns = {name: agent.cursor.turn for name, agent in team.seats.items()}
    snapshots.take(team.run_dir, "final")
    tiers.games.build_finished(team.build, "succeeded" if team.ended["by"] == DIRECTOR else "failed",
                               steps=sum(turns.values()))
    tiers.games.move(team.run, "succeeded")
    stage_for_play(team.run_dir, team.run)
    kept = OUTPUT / "studio" / out.name
    shutil.copytree(game_dir(team.run_dir), kept, dirs_exist_ok=True)
    outcome = {"run": team.run, **team.ended, "hours": round(meta["elapsed"] / 3600, 2),
               "usd": round(meta["usd"], 2), "turns": turns,
               "tickets": len(team.book["tickets"]), "workers": team.book["hired"], "kept": str(kept)}
    (out / "outcome.json").write_text(json.dumps(outcome, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tiers.log(f"done: {json.dumps(outcome, ensure_ascii=False)}")


if __name__ == "__main__":
    {"start": start, "resume": resume}[sys.argv[1]](HERE / sys.argv[2])
