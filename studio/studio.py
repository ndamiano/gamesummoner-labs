"""A game made by a studio of agents on Flash-Next, a private run on the prod path: a director, three
leads (creative, engineering, ux) and a fresh worker for each ticket a lead hands on. The director
calls meetings, gives leads tickets and accepts or rejects what comes back; a lead answers meetings
with propose, does a ticket or starts a worker on it with a brief, and calls deliver; a worker knows
only its brief and the files and is gone when it calls finish. Tickets, live workers and an open
meeting are kept in <label>/book.json. Everyone acts through the prod builder's python tool on the
one game folder and may only write what its lead owns (design/<name>/ for the director, creative and
ux, everything else for engineering). The director and the ux lead can show a screen to a model
that knows nothing about the game (blind_test, look_test). Everything anyone is told is a text file
in prompts/, and the tool schemas are tools.json. A label's folder holds ask.txt and, once started,
run.json, book.json, state/ (each context, saved every turn, so `resume` picks up where a stopped
run was), turns/, messages.jsonl, shots/ and outcome.json. The run stops when the director calls
end_run or after BUDGET seconds of running. Starts the GPU runner itself. Needs run.py up.
usage: studio.py start|resume <label>"""
import base64
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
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
LEAD_CALLS = ["send_message", "propose", "start_worker", "deliver", "tickets", "screenshot", "git"]
CALLS = {
    DIRECTOR: ["send_message", "meeting", "create_ticket", "tickets", "accept", "reject",
               "screenshot", "blind_test", "look_test", "end_run", "git"],
    "creative": [*LEAD_CALLS, "view_image", "look_test"],
    "engineering": LEAD_CALLS,
    "ux": [*LEAD_CALLS, "blind_test", "look_test"],
}
KINDS = {
    "creative": {"art": ["finish", "view_image", "git"], "space": ["finish", "git"]},
    "engineering": {"code": ["finish", "git"]},
    "ux": {"screens": ["finish", "screenshot", "git"]},
}
QUIET = ("python", "tickets", "screenshot", "view_image", "blind_test", "look_test", "git")
SHARED = ("list_files", "read_file", "write_file", "edit_file", "check_syntax", "play")
OWNED_CALLS = {"generate_media": "creative", "compose_world": "engineering"}
SCHEMAS = json.loads((HERE / "tools.json").read_text(encoding="utf-8"))
BUDGET = 48 * 3600
MEETING = 20 * 60
WORKER_TURNS = 150
ANSWER_TURNS = 5
GIT_SECONDS = 60
GIT_CHARS = 12000
CLOSED = ("accepted", "withdrawn")
TICK = 15
RETRY = 60
IMAGES = 2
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
    if len(parts) > 1 and parts[0] == "design" and parts[1] in CALLS:
        return parts[1]
    return "engineering"


def owned_tools(tools, who):
    def owned(fn):
        def call(**kw):
            path = str(kw.get("path") or "")
            if owner(path) != who:
                return {"ok": False, "error": text("not_yours", path=path, owner=owner(path))}
            return fn(**kw)
        return call

    def refused(name, whose):
        return lambda **_: {"ok": False, "error": text("not_your_call", call=name, owner=whose)}

    out = {name: tools[name] for name in SHARED}
    out["write_file"], out["edit_file"] = owned(tools["write_file"]), owned(tools["edit_file"])
    for name, whose in OWNED_CALLS.items():
        out[name] = tools[name] if whose == who else refused(name, whose)
    return out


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
        self.calls = KINDS[self.lead][job["kind"]] if job else CALLS[name]
        self.cursor = BuildCursor(build_id=team.build, max_steps=10 ** 9)
        self.inbox, self.waiting, self.told, self.report = [], name in LEADS, [], None
        self.rendering, self.reminded, self.dismissed, self.since = [], None, False, 0
        self.mail = threading.Condition()
        self.tools = owned_tools(team.tools, self.lead)
        self.schemas = [SCHEMAS[call] for call in ("python", *self.calls)]
        self.saved = team.out / "state" / f"{name}.json"
        if self.saved.exists():
            state = json.loads(self.saved.read_text(encoding="utf-8"))
            self.cursor = BuildCursor(**state["cursor"])
            self.inbox, self.waiting = state["inbox"], state["waiting"]
            self.rendering, self.reminded = state["rendering"], state["reminded"]

    def save(self):
        self.saved.parent.mkdir(parents=True, exist_ok=True)
        with self.mail:
            state = {"cursor": asdict(self.cursor), "inbox": list(self.inbox), "waiting": self.waiting,
                     "rendering": list(self.rendering), "reminded": self.reminded}
        fresh = self.saved.with_suffix(".tmp")
        fresh.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        os.replace(fresh, self.saved)

    def receive(self, body):
        with self.mail:
            self.inbox.append(body)
            self.mail.notify_all()

    def drain(self):
        got, self.inbox[:] = "\n\n".join(self.inbox), []
        return got

    def say(self, body, image=None):
        self.told.append(body)
        history = self.cursor.history
        last = history[-1]
        if image is None and len(history) > 1 and last["role"] == "user" and "image" not in last:
            last["content"] += "\n\n" + body
        else:
            history.append({"role": "user", "content": body, **({"image": str(image)} if image else {})})

    def open(self, mail):
        c = self.cursor
        c.started = True
        hours = BUDGET // 3600
        if self.job:
            parts = [text("worker"), text(f"worker_{self.job['kind']}")]
            opening = text("opening_worker", **self.job)
        elif self.name == DIRECTOR:
            parts = [text("director", hours=hours), text("studio", seat=self.name, hours=hours)]
            opening = text("opening_director", ask=self.team.ask_text)
        else:
            parts = [text(f"lead_{self.name}"), text("lead"), text("studio", seat=self.name, hours=hours)]
            opening = text("opening_lead", ask=self.team.ask_text)
        c.system = "\n\n".join([*parts, text("acting")])
        c.history = [{"role": "user", "content": opening + ("\n\n" + mail if mail else "")}]
        self.told.append(c.history[0]["content"])

    def wake(self):
        with self.mail:
            self.mail.wait_for(lambda: self.inbox or self.dismissed or self.team.over())
            if self.dismissed or self.team.over():
                return False
            got = self.drain()
        if not self.cursor.started:
            self.open(got)
        elif isinstance(self.waiting, str):
            self.cursor.history.append({"role": "tool", "tool_call_id": self.waiting, "content": got})
            self.told.append(got)
        else:
            self.say(got)
        self.waiting, self.since = False, 0
        return True

    def resting(self):
        return self.waiting is True and self.cursor.started and not self.inbox and not self.rendering

    def recall(self):
        if self.job:
            return text("recall_worker", **self.job)
        path = game_dir(self.team.run_dir) / "design" / self.name / "notes.md"
        notes = path.read_text(encoding="utf-8").strip() if path.exists() else "(nothing written yet)"
        return text("recall", seat=self.name, notes=notes)

    def sendable(self):
        history = self.cursor.history
        seen = [i for i, m in enumerate(history) if "image" in m][-IMAGES:]
        out = []
        for i, m in enumerate(history):
            if "image" in m:
                m = {k: v for k, v in m.items() if k != "image"}
                if i in seen and Path(history[i]["image"]).exists():
                    m["content"] = shown(m["content"], history[i]["image"])
                else:
                    m["content"] += " (no longer shown)"
            out.append(m)
        return out

    def turn(self):
        c, run_dir = self.cursor, self.team.run_dir
        if not c.started:
            self.open("")
        with self.mail:
            got = self.drain()
        if got:
            self.say(got)
        before = c.compacted
        cap = build_steps._infer(run_dir, c, self.ctx).max_tokens
        if c.compacted > before:
            self.say(self.recall())
        sent, told = len(c.history), list(self.told)
        result = self.team.ask(self.name, MessageBuilder(c.system).extend(self.sendable()).build(), self.schemas, cap)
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
        calls = calls or parse_tool_calls(content, self.schemas)
        c.turn += 1
        reply = {"role": "assistant", "content": content}
        if message.get("reasoning_content"):
            reply["reasoning_content"] = message["reasoning_content"]
        if not calls:
            c.no_call_streak += 1
            c.history.append(reply)
            if self.job and c.no_call_streak == 1:
                self.say(text("worker_stopped", **self.job))
            else:
                self.waiting = True
        else:
            if len(content) > 2000:
                reply["content"] = "[…analysis truncated…]\n" + content[-2000:]
            c.no_call_streak, self.reminded = 0, None
            call = {**calls[0], "id": calls[0].get("id") or f"call_{self.name}_{c.turn}"}
            c.history.append({**reply, "tool_calls": [call]})
            self.call(call)
            self.since += 1
            if not self.waiting and self.team.busy(self.name):
                self.waiting = call["function"]["name"] not in QUIET or self.since >= ANSWER_TURNS
            if len(calls) > 1 and not self.waiting and self.report is None:
                self.say(text("one_call", n=len(calls) - 1))
        self.told = []
        self.team.record(self.name, c.turn, usage, told, c.history[sent:])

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
        if name == "python":
            draws = self.lead == "creative"
            with self.team.lock:
                before = self.team.renders() if draws else set()
                build_steps._apply(self.tools, c, tc, self.team.run_dir)
                asked = self.team.renders() - before if draws else set()
            if asked:
                self.rendering, self.waiting = sorted(asked), True
            return
        args = parse_args(tc["function"].get("arguments"))
        if name not in self.calls:
            answer, image = f"There is no tool called {name}.", None
        else:
            answer, image = getattr(self, name)(args if isinstance(args, dict) else {})
        if answer is None:
            self.waiting = tc["id"]
            return
        c.history.append({"role": "tool", "tool_call_id": tc["id"], "content": answer})
        if image:
            self.say(f"What {name} shows:", image=image)

    def git(self, args):
        try:
            argv = shlex.split(str(args.get("args") or ""))
        except ValueError as error:
            return f"git could not read that: {error}", None
        env = {**os.environ, "GIT_DIR": str(Path(self.team.run_dir) / snapshots.REPO_DIR),
               "GIT_WORK_TREE": str(game_dir(self.team.run_dir)), "GIT_PAGER": "cat", "GIT_EDITOR": "true",
               "GIT_TERMINAL_PROMPT": "0", "GIT_AUTHOR_NAME": self.name, "GIT_COMMITTER_NAME": self.name,
               "GIT_AUTHOR_EMAIL": f"{self.name}@studio", "GIT_COMMITTER_EMAIL": f"{self.name}@studio"}
        with self.team.lock:
            if not (Path(env["GIT_DIR"]) / "HEAD").exists():
                subprocess.run(["git", "init", "--quiet"], env=env, capture_output=True)
            try:
                done = subprocess.run(["git", *argv], cwd=game_dir(self.team.run_dir), env=env, capture_output=True,
                                      text=True, errors="replace", timeout=GIT_SECONDS, stdin=subprocess.DEVNULL)
            except subprocess.TimeoutExpired:
                return f"git did not finish in {GIT_SECONDS} seconds and was stopped.", None
        out = (done.stdout + done.stderr).strip() or f"git exited {done.returncode} with no output."
        if len(out) > GIT_CHARS:
            out = out[:GIT_CHARS] + f"\n[{len(out) - GIT_CHARS} more characters not shown; narrow the command]"
        return out, None

    def send_message(self, args):
        to, body = args.get("to"), str(args.get("text") or "").strip()
        if to not in CALLS or to == self.name:
            others = ", ".join(s for s in CALLS if s != self.name)
            return f"There is nobody called {to!r} to send to. The others are {others}.", None
        if not body:
            return "The message had no text, so nothing was sent.", None
        self.team.post(self.name, to, f"Message from {self.name}:\n{body}")
        return f"Sent to {to}.", None

    def meeting(self, args):
        about = str(args.get("about") or "").strip()
        if not about:
            return "The meeting had no question, so it was not called.", None
        return self.team.meet(about), None

    def propose(self, args):
        body = str(args.get("text") or "").strip()
        if not body:
            return "The proposal had no text, so nothing was sent.", None
        return self.team.proposed(self.name, body), None

    def create_ticket(self, args):
        return self.team.create(args), None

    def tickets(self, args):
        return self.team.listing(), None

    def start_worker(self, args):
        return self.team.hire(self.name, args), None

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
        out = self.team.out / "shots" / f"{self.name}-{self.cursor.turn:04d}.png"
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
        question, messages = text("blind_question"), []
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
            return text("blind_failed", error=error), image
        pages[-1]["answer"] = answer
        kept.write_text(json.dumps(pages, indent=1, ensure_ascii=False), encoding="utf-8")
        self.team.append("blind.jsonl", {"at": time.time(), "by": self.name, "turn": self.cursor.turn,
                                         "js": args.get("js") or "", "new_player": bool(args.get("new_player")),
                                         "image": str(image), "answer": answer})
        return text("blind_answer", question=question, answer=answer, pages=len(pages)), image

    def look_test(self, args):
        found, image = self.screenshot(args)
        if image is None:
            return found, None
        question = text("look_question")
        answer, error = self.cold("look", [{"role": "user", "content": shown(question, image)}])
        if not answer:
            return text("blind_failed", error=error), image
        self.team.append("look.jsonl", {"at": time.time(), "by": self.name, "turn": self.cursor.turn,
                                        "js": args.get("js") or "", "image": str(image), "answer": answer})
        return text("look_answer", question=question, answer=answer), image

    def view_image(self, args):
        root = game_dir(self.team.run_dir).resolve()
        path = (root / str(args.get("path") or "")).resolve()
        if root not in path.parents or not path.is_file() or path.suffix.lower() not in PICTURES:
            return f"There is no image at {args.get('path')!r} in the project.", None
        with Image.open(path) as im:
            return f"{args['path']} is {im.width} by {im.height}.", path

    def end_run(self, args):
        self.team.end(self.name, str(args.get("summary") or ""))
        return "The run is over.", None

    def spent(self):
        return self.job and (self.dismissed or self.cursor.turn >= WORKER_TURNS
                             or (self.waiting is True and not self.rendering))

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
        self.lock, self.writing, self.stop = threading.Lock(), threading.Lock(), threading.Event()
        self.booking = threading.RLock()
        self.ended, self.elapsed, self.threads = None, 0, []
        self.tools = build_tools(state, build)
        kept = out / "book.json"
        self.book = json.loads(kept.read_text(encoding="utf-8")) if kept.exists() else {
            "tickets": [], "workers": {}, "queued": [], "meeting": None, "hired": 0}
        self.seats = {name: Agent(self, name) for name in CALLS}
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

    def post(self, sender, to, body):
        self.append("messages.jsonl", {"at": time.time(), "from": sender, "to": to, "text": body})
        tiers.log(f"{sender} -> {to}: {body}")
        with self.booking:
            if to == DIRECTOR and self.book["meeting"]:
                self.book["meeting"]["mail"].append(body)
                return self.keep()
        if to == DIRECTOR:
            body += "\n\n" + text("clock", hours=f"{self.elapsed / 3600:.1f}", budget=BUDGET // 3600)
        agent = self.seats.get(to) or self.workers.get(to)
        if agent:
            agent.receive(body)

    def ticket(self, tid):
        return next((t for t in self.book["tickets"] if t["id"] == str(tid or "").strip().upper()), None)

    def listing(self):
        with self.booking:
            rows = [f"{t['id']} [{t['status']}] {t['lead']}: {t['title']}"
                    + (f" (after {', '.join(t['after'])})" if t["after"] else "") for t in self.book["tickets"]]
        return "\n".join(rows) or "There are no tickets yet."

    def give(self, t):
        t["status"] = "given"
        self.post("harness", t["lead"], text("ticket_given", **t))

    def create(self, args):
        to, after = args.get("to"), [str(a).strip().upper() for a in args.get("after") or []]
        need = {k: str(args.get(k) or "").strip() for k in ("title", "what", "done")}
        if to not in LEADS:
            return f"There is no lead called {to!r}. The leads are {', '.join(LEADS)}."
        if not all(need.values()):
            return "A ticket needs a title, what is wanted, and how you will know it is finished. Nothing was made."
        with self.booking:
            unknown = [a for a in after if not self.ticket(a)]
            if unknown:
                return f"There is no ticket {', '.join(unknown)}, so nothing was made. {self.listing()}"
            t = {"id": f"T{len(self.book['tickets']) + 1}", "lead": to, **need, "after": after,
                 "status": "held", "at": round(self.elapsed), "report": "", "sent_back": 0}
            self.book["tickets"].append(t)
            open_after = [a for a in after if self.ticket(a)["status"] not in CLOSED]
            if not open_after:
                self.give(t)
            self.keep()
        tiers.log(f"ticket {t['id']} for {to}: {t['title']} [{t['status']}]")
        if open_after:
            return text("ticket_blocked", id=t["id"], after=", ".join(open_after))
        return f"Ticket {t['id']} given to {to}."

    def move(self, who, tid, status, note):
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
                stopped = self.dismiss(t)
                self.post("harness", DIRECTOR, text("ticket_ready", **t))
                answer = f"The director has been told ticket {t['id']} is ready."
                if stopped:
                    answer += " " + text("deliver_stopped_worker", id=t["id"])
            elif status == "rejected" and t["status"] in ("given", "held"):
                if not note:
                    return "Say why. Nothing was withdrawn."
                t["status"], t["closed"] = "withdrawn", round(self.elapsed)
                self.post("harness", t["lead"], text("ticket_withdrawn", **t, why=note))
                self.release()
                answer = f"Ticket {t['id']} is withdrawn."
            elif t["status"] != "ready":
                if status == "accepted" and t["status"] in ("given", "working", "rejected"):
                    self.post("harness", t["lead"], text("accept_wanted", **t))
                    return f"Ticket {t['id']} is {t['status']}; its lead has not delivered it, and has been told you want to accept it."
                return f"Ticket {t['id']} is {t['status']}; its lead has not delivered it."
            elif status == "rejected":
                if not note:
                    return "Say what you saw. Nothing was sent back."
                t["status"], t["sent_back"] = "rejected", t["sent_back"] + 1
                self.post("harness", t["lead"], text("ticket_rejected", **t, why=note))
                answer = f"Ticket {t['id']} is back with {t['lead']}."
            else:
                t["status"], t["closed"] = "accepted", round(self.elapsed)
                self.dismiss(t)
                self.post("harness", t["lead"], text("ticket_accepted", **t))
                self.release()
                answer = f"Ticket {t['id']} is accepted."
            self.keep()
        tiers.log(f"ticket {t['id']} {t['status']}")
        return answer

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

    def hire(self, lead, args):
        kind, brief = str(args.get("kind") or "").strip(), str(args.get("brief") or "").strip()
        with self.booking:
            t = self.ticket(args.get("ticket"))
            if not t or t["lead"] != lead or t["status"] in ("held", *CLOSED):
                return f"There is no open ticket {args.get('ticket')!r} of yours. {self.listing()}"
            if t["status"] == "ready":
                return text("worker_on_ready", id=t["id"])
            if kind not in KINDS[lead]:
                return f"Your workers are of kind {', '.join(KINDS[lead])}. No worker was started."
            if not brief:
                return "A worker knows only its brief, and this one was empty. No worker was started."
            busy = next((job for job in self.book["workers"].values() if job["lead"] == lead), None)
            if busy:
                ask = {"lead": lead, "ticket": t["id"], "kind": kind, "brief": brief}
                self.book["queued"] = [q for q in self.book["queued"] if (q["lead"], q["ticket"]) != (lead, t["id"])] + [ask]
                self.keep()
                return text("worker_queued", id=busy["id"], ticket=t["id"])
            self.book["hired"] += 1
            name = f"{lead}-{t['id']}-{self.book['hired']}"
            job = {"lead": lead, "kind": kind, "id": t["id"], "title": t["title"], "brief": brief}
            self.book["workers"][name], t["status"] = job, "working"
            self.keep()
            worker = self.workers[name] = Agent(self, name, job)
        tiers.log(f"{lead} started {name} ({kind})")
        self.start(worker)
        return f"A {kind} worker has started on ticket {t['id']}. You will be told when it reports."

    def left(self, worker):
        job = worker.job
        with self.booking:
            self.book["workers"].pop(worker.name, None)
            self.workers.pop(worker.name, None)
            self.book["queued"] = [q for q in self.book["queued"]
                                   if self.ticket(q["ticket"])["status"] not in ("ready", *CLOSED)]
            ask = next((q for q in self.book["queued"] if q["lead"] == job["lead"]), None)
            if ask:
                self.book["queued"].remove(ask)
            self.keep()
        if ask:
            self.hire(job["lead"], ask)
            self.post("harness", job["lead"], text("worker_dequeued", **ask))
        self.append("workers.jsonl", {"at": time.time(), "name": worker.name, **job, "turns": worker.cursor.turn,
                                      "report": worker.report})
        if worker.dismissed:
            return tiers.log(f"{worker.name} ended, its ticket was handed in")
        if worker.report is None:
            body = text("worker_spent", **job, turns=worker.cursor.turn)
        else:
            body = text("worker_report", **job, report=worker.report)
        self.post(worker.name, job["lead"], body)

    def meet(self, about):
        with self.booking:
            if self.book["meeting"]:
                return "A meeting is already open."
            self.book["meeting"] = {"about": about, "answers": {}, "mail": [], "at": time.time()}
            self.keep()
        self.append("meetings.jsonl", {"at": time.time(), "about": about})
        for lead in LEADS:
            self.post(DIRECTOR, lead, text("meeting", about=about))
        return None

    def proposed(self, lead, body):
        with self.booking:
            meeting = self.book["meeting"]
            if not meeting or lead in meeting["answers"]:
                self.append("proposals.jsonl", {"at": time.time(), "lead": lead, "text": body})
                self.post(lead, DIRECTOR, text("proposal", lead=lead, text=body))
                return "The director has your proposal."
            meeting["answers"][lead] = body
            self.keep()
            if len(meeting["answers"]) == len(LEADS):
                self.adjourn()
        return "Your answer is in the meeting."

    def adjourn(self):
        with self.booking:
            meeting, self.book["meeting"] = self.book["meeting"], None
            self.keep()
        answers = "\n\n".join(f"{lead}:\n{meeting['answers'].get(lead, '(no answer)')}" for lead in LEADS)
        self.append("meetings.jsonl", {"at": time.time(), "about": meeting["about"], "answers": meeting["answers"]})
        for lead in LEADS:
            self.post("harness", lead, text("meeting_answers", answers=answers))
        self.post("harness", DIRECTOR, "\n\n".join([text("meeting_answers", answers=answers), *meeting["mail"]]))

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
                self.post("harness", agent.name, text("art_landed", lines=lines))
        return bool(live)

    def held(self, name):
        with self.booking:
            tickets = self.book["tickets"]
            if name == DIRECTOR:
                rows = [t for t in tickets if t["status"] == "ready"]
            elif self.busy(name):
                rows = []
            else:
                rows = [t for t in tickets if t["lead"] == name and t["status"] in ("given", "working", "rejected")]
        return "\n".join(f"{t['id']} [{t['status']}] {t['title']}" for t in rows)

    def tick(self):
        rendering = self.art()
        with self.booking:
            meeting, working = self.book["meeting"], bool(self.book["workers"])
            if meeting and time.time() - meeting["at"] > MEETING:
                self.adjourn()
                return True
        for seat in self.seats.values():
            lines = seat.resting() and self.held(seat.name)
            if lines and lines != seat.reminded:
                seat.reminded = lines
                self.post("harness", seat.name, text("still_yours", lines=lines))
        if meeting or working or rendering:
            return True
        if all(seat.waiting and not seat.inbox for seat in self.seats.values()):
            self.post("harness", DIRECTOR, text("all_waiting"))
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
                watch()
        finally:
            self.halt()
            for thread in list(self.threads):
                thread.join()
            for agent in [*self.seats.values(), *self.workers.values()]:
                agent.save()


def start(out):
    ask = (out / "ask.txt").read_text(encoding="utf-8").strip()
    run = create_run(tiers.store.list_users()[0].id, private=True)
    tiers.games.charge_game(run, 0, GRANT)
    open_ask(run, ask)
    build = tiers.games.create_build(run, kind="build")
    tiers.games.build_started(build)
    tiers.games.move(run, "running", "building")
    seed_vendor(RunState(run).run_dir)
    (out / "run.json").write_text(json.dumps({"run": run, "build": build, "elapsed": 0}), encoding="utf-8")
    tiers.log(f"run {run}: {ask}")
    resume(out)


def resume(out):
    meta = json.loads((out / "run.json").read_text(encoding="utf-8"))
    state = RunState(meta["run"])
    entry = llm_models.seat("build", True)
    conn = LLMConnector.for_entry(entry, job_timeout_seconds=JOB_TIMEOUT)
    team = Team(out, state, meta["build"], ctx=build_steps._n_ctx(entry),
                ask=lambda name, messages, schemas, cap: conn.generate_with_tools(messages, schemas, max_tokens=cap))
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
    outcome = {"run": team.run, **team.ended, "hours": round(meta["elapsed"] / 3600, 2), "turns": turns,
               "tickets": len(team.book["tickets"]), "workers": team.book["hired"], "kept": str(kept)}
    (out / "outcome.json").write_text(json.dumps(outcome, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tiers.log(f"done: {json.dumps(outcome, ensure_ascii=False)}")


if __name__ == "__main__":
    {"start": start, "resume": resume}[sys.argv[1]](HERE / sys.argv[2])
