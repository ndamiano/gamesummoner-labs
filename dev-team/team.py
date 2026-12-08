"""A game made by a team of three long-lived agents on Flash-Next, a private run on the prod path.
Each seat (creative, product, engineering) is its own thread with its own context: it acts through
the prod builder's python tool on the one game folder, messages the other seats with send_message,
and stops with wait until a message arrives. A seat may only write the files it owns (design/<seat>/
for creative and product, everything else for engineering); only creative makes art; product and
creative can look at the screen; product can show a screen to a model that knows nothing about the
game (blind_test, one conversation per player, kept in blind.json) and ends the run. The window is kept by the prod builder's
compaction, after which a seat is shown its notes file again. Everything a seat is told is a text
file in prompts/, and the tool schemas are tools.json. A label's folder holds ask.txt and, once
started, run.json, state/ (each seat's context, saved every turn, so `resume` picks up where a
stopped run was), turns/, messages.jsonl, shots/ and outcome.json. The run stops when product calls
end_run or after BUDGET seconds of running. Starts the GPU runner itself. Needs run.py up.
usage: team.py start|resume <label>"""
import base64
import io
import json
import os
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

SEATS = {
    "creative": {"calls": ["send_message", "wait", "screenshot", "view_image"], "waits": False},
    "product": {"calls": ["send_message", "wait", "screenshot", "blind_test", "end_run"], "waits": True},
    "engineering": {"calls": ["send_message", "wait"], "waits": True},
}
SHARED = ("list_files", "read_file", "write_file", "edit_file", "check_syntax", "play")
OWNED_CALLS = {"generate_media": "creative", "compose_world": "engineering"}
SCHEMAS = json.loads((HERE / "tools.json").read_text(encoding="utf-8"))
BUDGET = 48 * 3600
WAIT = 30 * 60
TICK = 15
RETRY = 60
IMAGES = 2
BLIND_PAGES = 8
BLIND_TOKENS = 6000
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
    if len(parts) > 1 and parts[0] == "design" and parts[1] in SEATS:
        return parts[1]
    return "engineering"


def seat_tools(tools, seat):
    def owned(fn):
        def call(**kw):
            path = str(kw.get("path") or "")
            if owner(path) != seat:
                return {"ok": False, "error": text("not_yours", path=path, owner=owner(path))}
            return fn(**kw)
        return call

    def refused(name, who):
        return lambda **_: {"ok": False, "error": text("not_your_call", call=name, owner=who)}

    out = {name: tools[name] for name in SHARED}
    out["write_file"], out["edit_file"] = owned(tools["write_file"]), owned(tools["edit_file"])
    for name, who in OWNED_CALLS.items():
        out[name] = tools[name] if who == seat else refused(name, who)
    return out


def shoot(root, js, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        done = subprocess.run([sys.executable, str(HERE / "shot.py")], capture_output=True, text=True, timeout=120,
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


class Seat:
    def __init__(self, team, name):
        self.team, self.name = team, name
        self.cursor = BuildCursor(build_id=team.build, max_steps=10 ** 9)
        self.inbox, self.waiting, self.told = [], SEATS[name]["waits"], []
        self.mail = threading.Condition()
        self.tools = seat_tools(team.tools, name)
        self.schemas = [SCHEMAS[call] for call in ("python", *SEATS[name]["calls"])]
        self.saved = team.out / "state" / f"{name}.json"
        if self.saved.exists():
            state = json.loads(self.saved.read_text(encoding="utf-8"))
            self.cursor = BuildCursor(**state["cursor"])
            self.inbox, self.waiting = state["inbox"], state["waiting"]

    def save(self):
        self.saved.parent.mkdir(parents=True, exist_ok=True)
        with self.mail:
            state = {"cursor": asdict(self.cursor), "inbox": list(self.inbox), "waiting": self.waiting}
        fresh = self.saved.with_suffix(".tmp")
        fresh.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        os.replace(fresh, self.saved)

    def deliver(self, body):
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
        c.system = "\n\n".join([text(self.name, hours=hours), text("team", seat=self.name, hours=hours), text("acting")])
        opening = text(f"opening_{self.name}", ask=self.team.ask_text)
        c.history = [{"role": "user", "content": opening + ("\n\n" + mail if mail else "")}]
        self.told.append(c.history[0]["content"])

    def wake(self):
        with self.mail:
            self.mail.wait_for(lambda: self.inbox or self.team.over(), timeout=WAIT)
            got = self.drain()
        if self.team.over() or not (got or self.cursor.started):
            if got:
                self.deliver(got)
            return False
        body = got or text("no_mail", minutes=WAIT // 60)
        if not self.cursor.started:
            self.open(body)
        elif isinstance(self.waiting, str):
            self.cursor.history.append({"role": "tool", "tool_call_id": self.waiting, "content": body})
            self.told.append(body)
        else:
            self.say(body)
        self.waiting = False
        return True

    def notes(self):
        path = game_dir(self.team.run_dir) / "design" / self.name / "notes.md"
        return path.read_text(encoding="utf-8").strip() if path.exists() else "(nothing written yet)"

    def sendable(self):
        history = self.cursor.history
        shown = [i for i, m in enumerate(history) if "image" in m][-IMAGES:]
        out = []
        for i, m in enumerate(history):
            if "image" in m:
                m = {k: v for k, v in m.items() if k != "image"}
                if i in shown and Path(history[i]["image"]).exists():
                    m["content"] = [{"type": "text", "text": m["content"]},
                                    {"type": "image_url", "image_url": {"url": data_url(history[i]["image"])}}]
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
            self.say(text("recall", seat=self.name, notes=self.notes()))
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
            c.history += [reply, {"role": "user", "content": text("nudge")}]
            if c.no_call_streak >= build_steps._NO_CALL_GIVE_UP:
                c.no_call_streak, self.waiting = 0, True
        else:
            if len(content) > 2000:
                reply["content"] = "[…analysis truncated…]\n" + content[-2000:]
            c.no_call_streak = 0
            call = {**calls[0], "id": calls[0].get("id") or f"call_{self.name}_{c.turn}"}
            c.history.append({**reply, "tool_calls": [call]})
            self.call(call)
            if len(calls) > 1 and not self.waiting:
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
            with self.team.lock:
                build_steps._apply(self.tools, c, tc, self.team.run_dir)
            return
        args = parse_args(tc["function"].get("arguments"))
        if name not in SEATS[self.name]["calls"]:
            answer, image = f"There is no tool called {name}.", None
        elif name == "wait":
            self.waiting = tc["id"]
            return
        else:
            answer, image = getattr(self, name)(args if isinstance(args, dict) else {})
        c.history.append({"role": "tool", "tool_call_id": tc["id"], "content": answer})
        if image:
            self.say(f"What {name} shows:", image=image)

    def send_message(self, args):
        to, body = args.get("to"), str(args.get("text") or "").strip()
        if to not in SEATS or to == self.name:
            others = ", ".join(s for s in SEATS if s != self.name)
            return f"There is no seat called {to!r} to send to. The other seats are {others}.", None
        if not body:
            return "The message had no text, so nothing was sent.", None
        self.team.post(self.name, to, body)
        return f"Sent to {to}.", None

    def screenshot(self, args):
        out = self.team.out / "shots" / f"{self.name}-{self.cursor.turn:04d}.png"
        with self.team.lock:
            found = shoot(game_dir(self.team.run_dir), str(args.get("js") or ""), out)
        if not found.pop("ok"):
            return found["error"], None
        return json.dumps(found, ensure_ascii=False), out if out.exists() else None

    def blind_test(self, args):
        found, image = self.screenshot(args)
        if image is None:
            return found, None
        kept = self.team.out / "blind.json"
        pages = [] if args.get("new_player") or not kept.exists() else json.loads(kept.read_text(encoding="utf-8"))
        pages = pages[-(BLIND_PAGES - 1):] + [{"image": str(image)}]
        question, messages = text("blind_question"), []
        for i, page in enumerate(pages):
            if i >= len(pages) - IMAGES and Path(page["image"]).exists():
                content = [{"type": "text", "text": question},
                           {"type": "image_url", "image_url": {"url": data_url(page["image"])}}]
            else:
                content = question + " (no longer shown)"
            messages.append({"role": "user", "content": content})
            if "answer" in page:
                messages.append({"role": "assistant", "content": page["answer"]})
        result = self.team.ask("blind", messages, [], BLIND_TOKENS)
        answer = ((result.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        if not answer.strip():
            return text("blind_failed", error=result.get("error") or "the reply was empty"), image
        pages[-1]["answer"] = answer
        kept.write_text(json.dumps(pages, indent=1, ensure_ascii=False), encoding="utf-8")
        self.team.append("blind.jsonl", {"at": time.time(), "turn": self.cursor.turn, "js": args.get("js") or "",
                                         "new_player": bool(args.get("new_player")), "image": str(image), "answer": answer})
        return text("blind_answer", question=question, answer=answer, pages=len(pages)), image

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

    def run(self):
        self.ctx = self.team.ctx
        with run_scope(self.team.run, self.team.build):
            while not self.team.over():
                try:
                    if self.waiting and not self.wake():
                        continue
                    self.turn()
                    self.save()
                except Exception:
                    tiers.log(f"{self.name}: the turn raised:\n{traceback.format_exc()}")
                    self.team.stop.wait(RETRY)


class Team:
    def __init__(self, out, state, build, ask, ctx):
        self.out, self.run, self.run_dir, self.build = out, state.run_id, state.run_dir, build
        self.ask, self.ctx = ask, ctx
        self.ask_text = (out / "ask.txt").read_text(encoding="utf-8").strip()
        self.lock, self.writing, self.stop = threading.Lock(), threading.Lock(), threading.Event()
        self.ended, self.told, self.elapsed = None, set(), 0
        self.tools = build_tools(state, build)
        self.seats = {name: Seat(self, name) for name in SEATS}

    def over(self):
        return self.stop.is_set()

    def end(self, by, summary):
        if self.ended is None:
            self.ended = {"by": by, "summary": summary}
            tiers.log(f"ended by {by}: {summary}")
        self.halt()

    def halt(self):
        self.stop.set()
        for seat in self.seats.values():
            with seat.mail:
                seat.mail.notify_all()

    def post(self, sender, to, body):
        self.append("messages.jsonl", {"at": time.time(), "from": sender, "to": to, "text": body})
        tiers.log(f"{sender} -> {to}: {body}")
        body = f"Message from {sender}:\n{body}" if sender in SEATS else body
        if to == "product":
            body += "\n\n" + text("clock", hours=f"{self.elapsed / 3600:.1f}", budget=BUDGET // 3600)
        self.seats[to].deliver(body)

    def record(self, seat, turn, usage, told, added):
        self.append(f"turns/{seat}.jsonl", {"at": time.time(), "turn": turn, "usage": usage, "told": told, "added": added})
        calls = [tc["function"]["name"] for m in added for tc in m.get("tool_calls") or []]
        tiers.log(f"{seat} turn {turn}: {', '.join(calls) or 'no call'}")

    def append(self, name, row):
        path = self.out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.writing, path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def art(self):
        entries = assets.read_manifest(self.run_dir)
        lines = []
        for e in entries:
            if e["id"] in self.told:
                continue
            if e.get("refused"):
                lines.append(f"{e['id']} was refused: {e['refused']}")
            elif assets.landed(self.run, e):
                lines.append(f"{e['id']} at {e['file']}" + (f" (flagged: {e['defect']})" if e.get("defect") else ""))
            else:
                continue
            self.told.add(e["id"])
        if lines:
            self.post("harness", "creative", text("art_landed", lines="\n".join(lines)))
        return bool(assets._pending(self.run, self.run_dir, entries))

    def tick(self):
        rendering = self.art()
        if not rendering and all(seat.waiting and not seat.inbox for seat in self.seats.values()):
            self.post("harness", "product", text("all_waiting"))
            return True
        return rendering

    def work(self, watch=lambda: None):
        threads = [threading.Thread(target=seat.run, name=name) for name, seat in self.seats.items()]
        for thread in threads:
            thread.start()
        try:
            while not self.stop.wait(TICK):
                watch()
        finally:
            self.halt()
            for thread in threads:
                thread.join()
            for seat in self.seats.values():
                seat.save()


def start(out):
    ask = (out / "ask.txt").read_text(encoding="utf-8").strip()
    run = create_run(tiers.store.list_users()[0].id, private=True)
    tiers.games.charge_game(run, 0, GRANT)
    open_ask(run, ask)
    build = tiers.games.create_build(run, kind="build")
    tiers.games.build_started(build)
    tiers.games.move(run, "running", "building")
    seed_vendor(RunState(run).run_dir)
    (out / "run.json").write_text(json.dumps({"run": run, "build": build, "elapsed": 0, "told": []}), encoding="utf-8")
    tiers.log(f"run {run}: {ask}")
    resume(out)


def resume(out):
    meta = json.loads((out / "run.json").read_text(encoding="utf-8"))
    state = RunState(meta["run"])
    entry = llm_models.seat("build", True)
    conn = LLMConnector.for_entry(entry, job_timeout_seconds=JOB_TIMEOUT)
    team = Team(out, state, meta["build"], ctx=build_steps._n_ctx(entry),
                ask=lambda seat, messages, schemas, cap: conn.generate_with_tools(messages, schemas, max_tokens=cap))
    team.told, team.elapsed = set(meta["told"]), meta["elapsed"]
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
            tiers.log("no job for a while with a seat mid-turn, restarting the GPU runner")
            clock["since"] = now
            services.restart_runner()
        if meta["elapsed"] // 3600 > clock["hour"]:
            clock["hour"] = int(meta["elapsed"] // 3600)
            label = f"hour {clock['hour']}"
            tiers.log(f"{label}: snapshot {snapshots.take(team.run_dir, label)}")
        meta["told"] = sorted(team.told)
        (out / "run.json").write_text(json.dumps(meta), encoding="utf-8")

    try:
        team.work(watch)
    finally:
        meta["told"] = sorted(team.told)
        (out / "run.json").write_text(json.dumps(meta), encoding="utf-8")
        services.stop()
    if team.ended is None:
        return tiers.log(f"stopped by hand at {meta['elapsed'] / 3600:.1f} hours; `resume` carries on")
    turns = {name: seat.cursor.turn for name, seat in team.seats.items()}
    snapshots.take(team.run_dir, "final")
    tiers.games.build_finished(team.build, "succeeded" if team.ended["by"] == "product" else "failed",
                               steps=sum(turns.values()))
    tiers.games.move(team.run, "succeeded")
    stage_for_play(team.run_dir, team.run)
    kept = OUTPUT / "dev-team" / out.name
    shutil.copytree(game_dir(team.run_dir), kept, dirs_exist_ok=True)
    outcome = {"run": team.run, **team.ended, "hours": round(meta["elapsed"] / 3600, 2), "turns": turns, "kept": str(kept)}
    (out / "outcome.json").write_text(json.dumps(outcome, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tiers.log(f"done: {json.dumps(outcome, ensure_ascii=False)}")


if __name__ == "__main__":
    {"start": start, "resume": resume}[sys.argv[1]](HERE / sys.argv[2])
