"""The studio loop driven by a scripted model: no GPU, no run, no jobs. Real tools, real files, a real page."""
import json
import sys
import threading
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import studio as lab
from maestro.codegen.staging import game_dir, seed_vendor

PAGE = ('<canvas id=c width=320 height=180></canvas><script>const x = document.getElementById("c").getContext("2d");'
        'x.fillStyle = "#c33"; x.fillRect(0, 0, 320, 180); window.__game = {state: {wave: 1}};</script>')
COLD = {"blind": "I can press start.", "look": "Give the route a visible start and end."}


def call(name, **args):
    return {"function": {"name": name, "arguments": json.dumps(args)}}


def python(code):
    return call("python", code=code)


class Scripted:
    """Each agent has steps in order, (trigger, call); the next step runs once its trigger is in what the agent has been shown, and until then the agent replies with no call. A step that is a function is called for its call, so it can hold the reply back."""

    def __init__(self, script):
        self.script, self.seen = script, {}

    def __call__(self, who, messages, schemas, cap):
        self.seen.setdefault(who, []).append(messages)
        if who in COLD:
            return {"choices": [{"message": {"content": COLD[who]}}]}
        steps = self.script.get(who) or self.script.get(who.rsplit("-", 1)[0]) or []
        if steps and steps[0][0] in json.dumps(messages):
            step = steps.pop(0)[1]
            calls = [step() if callable(step) else step]
        else:
            calls = []
        size = sum(len(m["content"]) if isinstance(m["content"], str) else 3000 for m in messages)
        return {"choices": [{"message": {"content": "", "tool_calls": calls}}], "usage": {"prompt_tokens": size // 3}}


def make(tmp_path, script):
    out = tmp_path / "label"
    out.mkdir(exist_ok=True)
    (out / "ask.txt").write_text("a tower defense game where cats defend a fish market\n")
    state = types.SimpleNamespace(run_id="dryrun", run_dir=tmp_path / "run")
    game_dir(state.run_dir).mkdir(parents=True, exist_ok=True)
    seed_vendor(state.run_dir)
    model = Scripted(script)
    team = lab.Team(out, state, "drybuild", ask=model, ctx=131072)
    team.renders = set
    return team, model


def held_until(done, then=python("print(list_files())")):
    def step():
        until = time.time() + 60
        while not done() and time.time() < until:
            time.sleep(0.05)
        return then
    return step


def said(team, name):
    rows = [json.loads(line) for line in (team.out / "turns" / f"{name}.jsonl").read_text().splitlines()]
    return "\n".join(part for row in rows for part in [*row["told"], *(str(m["content"]) for m in row["added"])])


def deadline(team, seconds=90):
    until = time.time() + seconds
    return lambda: time.time() > until and team.end("test", "the script never finished")


def test_a_meeting_becomes_tickets_that_leads_and_fresh_workers_carry_to_an_accepted_game(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "TICK", 0.2)
    monkeypatch.setattr(lab, "WORKER_TURNS", 3)
    box = {}
    team, model = make(tmp_path, {
        "director": [
            ("", call("meeting", about="What should milestone one hold?")),
            ("", call("create_ticket", to="product", title="x", what="x", done="x")),
            ("", call("create_ticket", to="engineering", title="A page that runs",
                      what="index.html with window.__game.state.wave.", done="state.wave reads 1")),
            ("", call("create_ticket", to="ux", title="The HUD", what="What is drawn over the play space.",
                      done="design/ux/hud.md says where each thing sits", after=["T1"])),
            ("", call("create_ticket", to="ux", title="x", what="x", done="x", after=["T9"])),
            ("", call("accept", ticket="T1")),
            ("index.html draws the page", call("reject", ticket="T1", why="There is no wave on state.")),
            ("wave is on state now", call("accept", ticket="t1")),
            ("", call("create_ticket", to="creative", title="Cat sprite", what="One cat.", done="it is in assets")),
            ("", held_until(lambda: {"ux-T2", "creative-T3"} <= {w.rsplit("-", 1)[0] for w in box["team"].workers},
                            call("send_message", to="ux", text="How is the HUD?"))),
            ("", call("send_message", to="creative", text="How is the cat?")),
            ("hud spec written", call("look_test", js="return window.__game.state.wave")),
            ("", call("send_message", to="ux", text="Anything else?")),
            ("", held_until(lambda: "no worker can start on it" in said(box["team"], "ux"), call("accept", ticket="T2"))),
            ("", call("send_message", to="creative", text="And now?")),
            ("art is under way", held_until(lambda: not any(w.startswith("ux") for w in box["team"].workers),
                                            call("tickets"))),
            ("", call("create_ticket", to="ux", title="Oops", what="Not ux work.", done="x")),
            ("", call("reject", ticket="T4", why="Mine by mistake.")),
            ("", call("end_run", summary="wave 1 is on the screen")),
        ],
        "engineering": [
            ("milestone one", call("propose", text="One page, state on window.__game.")),
            ("A page that runs", call("start_worker", ticket="T1", kind="art", brief="draw it")),
            ("", call("start_worker", ticket="T1", kind="code", brief="Write index.html with a canvas.")),
            ("page written", call("deliver", ticket="T1", report="index.html draws the page")),
            ("no wave on state", call("start_worker", ticket="T1", kind="code", brief="Put wave on state.")),
            ("used all 3 of its turns", python(f"print(write_file(path='index.html', content={PAGE!r}))\n"
                                               "print(play(js='return window.__game.state.wave', seconds=5))")),
            ("", call("deliver", ticket="T1", report="wave is on state now")),
            ("", call("propose", text="Next, a second map.")),
        ],
        "engineering-T1-1": [
            ("", python('print(write_file(path="index.html", content="draft"))\n'
                        'print(write_file(path="design/creative/style.md", content="mine now"))\n'
                        'print(generate_media(id="cat", kind="sprite", subject="a cat", style="flat"))')),
            ("", call("finish", report="page written")),
        ],
        "engineering-T1-2": [("", python("print(list_files())"))] * 3,
        "ux": [
            ("milestone one", call("propose", text="A HUD over the play space.")),
            ("The HUD", python('print(write_file(path="design/ux/hud.md", content="Lives top left."))\n'
                               'print(write_file(path="index.html", content="mine now"))')),
            ("", call("blind_test", js="")),
            ("", call("start_worker", ticket="T2", kind="screens", brief="Check the HUD on the page.")),
            ("", call("deliver", ticket="T2", report="hud spec written")),
            ("Anything else?", call("start_worker", ticket="T2", kind="screens", brief="Check it again.")),
        ],
        "ux-T2": [("", held_until(lambda: box["team"].ticket("T2")["status"] == "accepted"))],
        "creative-T3": [("", held_until(lambda: box["team"].book["queued"], call("finish", report="cat drawn"))),
                        ("", held_until(lambda: box["team"].over()))],
        "creative": [
            ("milestone one", call("propose", text="The docks at night.")),
            ("Cat sprite", call("start_worker", ticket="T3", kind="art", brief="One cat, flat colours.")),
            ("", call("start_worker", ticket="T3", kind="art", brief="Another.")),
            ("", call("send_message", to="director", text="art is under way")),
        ],
    })
    box["team"] = team
    team.work(deadline(team))
    root = game_dir(team.run_dir)

    assert team.ended == {"by": "director", "summary": "wave 1 is on the screen"}
    assert (root / "index.html").read_text() == PAGE
    assert (root / "design/ux/hud.md").read_text() == "Lives top left."
    assert not (root / "design/creative/style.md").exists()

    director = said(team, "director")
    assert ("The meeting's answers:\n\ncreative:\nThe docks at night.\n\nengineering:\nOne page, state on "
            "window.__game.\n\nux:\nA HUD over the play space.") in director
    assert "There is no lead called 'product'" in director
    assert "Ticket T1 given to engineering." in director
    assert "Ticket T2 comes after T1, which the director has not accepted yet." in director
    assert "There is no ticket T9, so nothing was made." in director
    assert "; its lead has not delivered it, and has been told you want to accept it." in director
    assert "The director tried to accept ticket T1 (A page that runs), but you have not delivered it." in said(team, "engineering")
    assert "Ticket T4 is withdrawn." in director and "The director withdrew ticket T4 (Oops). It is no longer yours:\n\nMine by mistake." in said(team, "ux")
    assert "The engineering lead says ticket T1 (A page that runs) is ready:\n\nindex.html draws the page" in director
    assert "Finished when: state.wave reads 1\n\n[0.0 of the studio's 48 hours are used.]" in director
    assert "The engineering lead proposes:\n\nNext, a second map." in director
    assert 'asked "This is my game. How can I make it look better?" They said:\n\nGive the route' in director
    assert "T1 [accepted] engineering: A page that runs\nT2 [accepted] ux: The HUD (after T1)\nT3 [working] creative" in director

    engineering = said(team, "engineering")
    assert "The director has called a meeting and asks every lead:\n\nWhat should milestone one hold?" in engineering
    assert "The meeting's answers:\n\ncreative:\nThe docks at night." in engineering
    assert "Your workers are of kind code. No worker was started." in engineering
    assert "The worker on ticket T1 (A page that runs) reports:\n\npage written" in engineering
    assert "The director sent ticket T1 (A page that runs) back:\n\nThere is no wave on state." in engineering
    assert "'result': 1" in engineering
    assert "The director accepted ticket T1 (A page that runs)." in engineering

    first = model.seen["engineering-T1-1"][0]
    assert len(first) == 2 and first[1]["content"] == "Ticket T1: A page that runs\n\nWrite index.html with a canvas."
    assert "milestone one" not in json.dumps(model.seen["engineering-T1-1"])
    worker = said(team, "engineering-T1-1")
    assert "design/creative/style.md is creative's file" in worker
    assert "generate_media is creative's to call" in worker
    assert len(model.seen["engineering-T1-2"]) == 3

    ux = said(team, "ux")
    assert "The director has given you ticket T2: The HUD" in ux and "index.html is engineering's file" in ux
    assert "I can press start." in ux and "The worker on ticket T2" not in ux
    assert ("The director has been told ticket T2 is ready. Your worker on ticket T2 was still running and has been "
            "stopped") in ux
    assert "Ticket T2 is delivered and with the director, so no worker can start on it." in ux
    assert "This one is queued for ticket T3 and starts when that one ends." in said(team, "creative")
    assert "Your queued worker has started on ticket T3." in said(team, "creative")

    tickets = {t["id"]: t for t in team.book["tickets"]}
    assert [t["status"] for t in tickets.values()] == ["accepted", "accepted", "working", "withdrawn"]
    assert tickets["T1"]["sent_back"] == 1 and tickets["T2"]["sent_back"] == 0
    left = [json.loads(line) for line in (team.out / "workers.jsonl").read_text().splitlines()]
    assert sorted((w["name"][:-2], w["turns"], w["report"]) for w in left) == [
        ("creative-T3", 1, "cat drawn"), ("engineering-T1", 2, "page written"), ("engineering-T1", 3, None),
        ("ux-T2", 1, None)]

    again, _ = make(tmp_path, {})
    artist = next(iter(team.workers))
    assert again.book == team.book and list(again.workers) == [artist] and artist.startswith("creative-T3-")
    assert again.workers[artist].cursor.history == team.workers[artist].cursor.history
    assert again.seats["director"].cursor.history == team.seats["director"].cursor.history


def test_a_silent_lead_is_reminded_once_of_the_ticket_it_holds_and_an_idle_studio_wakes_the_director(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "TICK", 0.2)
    monkeypatch.setattr(lab, "MEETING", 0)
    team, model = make(tmp_path, {
        "director": [
            ("", call("meeting", about="What next?")),
            ("The meeting's answers", call("create_ticket", to="creative", title="A cat", what="One cat.", done="it is drawn")),
            ("nothing will happen until you act", call("end_run", summary="nothing left")),
        ],
        "ux": [
            ("What next?", call("propose", text="Bigger buttons.")),
            ("", call("send_message", to="director", text="The font is missing.")),
        ],
    })
    late, ticks = deadline(team), []

    def watch():
        late()
        if "ux" in model.seen and len(model.seen["ux"]) >= 3:
            ticks.append(team.tick())

    team.work(watch)
    assert team.ended == {"by": "director", "summary": "nothing left"}
    director = said(team, "director")
    assert "creative:\n(no answer)\n\nengineering:\n(no answer)\n\nux:\nBigger buttons." in director
    assert director.index("The meeting's answers") < director.index("Message from ux:\nThe font is missing.")
    assert "Message from ux" not in json.dumps(model.seen["director"][0])
    assert team.book["meeting"] is None and ticks[0] is True
    creative = said(team, "creative")
    assert creative.count("You stopped, and this is still with you:\n\nT1 [given] A cat") == 1
    assert len(model.seen["creative"]) == 4


def test_an_art_worker_that_asks_for_art_takes_no_turn_until_all_of_it_has_landed(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "TICK", 0.2)
    monkeypatch.setattr(lab.assets, "landed", lambda run, e: e["id"] == "cat")
    team, model = make(tmp_path, {
        "director": [
            ("", call("create_ticket", to="creative", title="Two sprites", what="A cat and a rat.", done="both drawn")),
            ("cat drawn, rat failed", call("end_run", summary="drawn")),
        ],
        "creative": [
            ("Two sprites", call("start_worker", ticket="T1", kind="art", brief="Draw a cat and a rat.")),
            ("cat drawn", call("deliver", ticket="T1", report="cat drawn, rat failed")),
        ],
        "creative-T1": [
            ("", python("print('asked')")),
            ("Art has landed", call("finish", report="cat drawn")),
        ],
    })
    manifest = lab.assets.manifest_path(team.run_dir)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({"images": [{"id": "cat", "file": "assets/cat.png", "prompt": "a cat", "defect": "cropped"},
                                               {"id": "rat", "file": "assets/rat.png", "prompt": "a rat"}]}))
    live, asked, parked = {"cat", "rat"}, [], []

    def renders():
        if threading.current_thread().name == "creative-T1-1":
            asked.append(1)
        return set() if asked == [1] else set(live)

    team.renders = renders
    late = deadline(team)

    def watch():
        late()
        worker = next(iter(team.workers.values()), None)
        if worker and worker.rendering:
            team.tick()
            parked.append((list(worker.rendering), len(model.seen[worker.name])))
            live.discard("rat" if len(parked) > 1 else "cat")
        team.tick()

    team.work(watch)
    assert team.ended == {"by": "director", "summary": "drawn"}
    assert parked == [(["cat", "rat"], 1), (["cat", "rat"], 1)]
    assert "Art has landed:\ncat at assets/cat.png (flagged: cropped)\nrat did not render" in said(team, "creative-T1-1")
    assert "Art has landed" not in said(team, "creative")
    left = [json.loads(line) for line in (team.out / "workers.jsonl").read_text().splitlines()]
    assert [(w["name"], w["turns"], w["report"]) for w in left] == [("creative-T1-1", 2, "cat drawn")]


def test_a_seat_commits_a_file_with_git_and_gets_it_back_after_breaking_it(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "TICK", 0.2)
    monkeypatch.setattr(lab, "MEETING", 0)
    team, model = make(tmp_path, {
        "director": [
            ("", python("write_file('design/director/plan.md', 'the whole plan\\n')")),
            ("design/director/plan.md", call("git", args="add --all")),
            ("git exited 0 with no output", call("git", args='commit -m "the plan as agreed"')),
            ("the plan as agreed", python("write_file('design/director/plan.md', 'half\\n'); print('cut short')")),
            ("cut short", call("git", args="diff --stat")),
            ("1 deletion", call("git", args="restore design/director/plan.md")),
            ("1 deletion", call("git", args="log --format=%an:%s")),
            ("director:the plan as agreed", call("git", args='log "unclosed')),
            ("git could not read that", call("end_run", summary="restored")),
        ],
    })
    team.work(deadline(team))
    assert team.ended == {"by": "director", "summary": "restored"}
    assert (game_dir(team.run_dir) / "design/director/plan.md").read_text() == "the whole plan\n"
    assert not (game_dir(team.run_dir) / ".git").exists()
