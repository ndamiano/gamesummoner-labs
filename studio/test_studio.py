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


def do(name, **args):
    return python(f"print({name}(**{args!r}))")


class Scripted:
    """Each agent has steps in order, (trigger, call); the next step runs once its trigger is in what the agent has been shown, and until then the agent replies with no call. A step that is a function is called for its call, so it can hold the reply back, and a step that is a string is a reply in words with no call."""

    def __init__(self, script):
        self.script, self.seen = script, {}

    def __call__(self, who, messages, schemas, cap):
        self.seen.setdefault(who, []).append(messages)
        if who in COLD:
            return {"choices": [{"message": {"content": COLD[who]}}]}
        steps = self.script.get(who) or self.script.get(who.rsplit("-", 1)[0]) or []
        words, calls = "", []
        if steps and steps[0][0] in json.dumps(messages):
            step = steps.pop(0)[1]
            if isinstance(step, str):
                words = step
            else:
                calls = [step() if callable(step) else step]
        size = sum(len(m["content"]) if isinstance(m["content"], str) else 3000 for m in messages)
        return {"choices": [{"message": {"content": words, "tool_calls": calls}}], "usage": {"prompt_tokens": size // 3}}


PREMISE = {"creative": [("is not written yet", python('print(write_file(path="design/creative/premise.md", content="Cats guard the stalls."))')),
                        ("", do("send_message", to="director", text="The premise is in."))],
           "engineering": [("Cats guard the stalls.", do("propose", text="A canvas page."))],
           "ux": [("Cats guard the stalls.", do("propose", text="A title screen."))]}


def make(tmp_path, script):
    script = {who: [*PREMISE.get(who, []), *script.get(who, [])] for who in {*PREMISE, *script}}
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


def test_a_meeting_becomes_tickets_that_fresh_workers_pick_up_and_leads_carry_to_an_accepted_game(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "TICK", 0.2)
    monkeypatch.setattr(lab, "WORKER_TURNS", 3)
    box = {}
    live = lambda: {w.rsplit("-", 1)[0] for w in box["team"].workers}
    team, model = make(tmp_path, {
        "director": [
            ("", do("meeting", about="What should milestone one hold?")),
            ("", python('print(create_ticket(to="product", title="x", what="x", done="x"))\n'
                        'print(write_file(path="data/done.json", content="{}"))')),
            ("", python('print(create_ticket(to="engineering", title="A page that runs", '
                        'what="index.html with window.__game.state.wave.", done="state.wave reads 1"))\n'
                        'print(create_ticket("ux", "The HUD", "What is drawn over the play space.", '
                        '"design/ux/hud.md says where each thing sits", ["T1"]))\n'
                        'print(create_ticket(to="ux", title="x", what="x", done="x", after="T9"))\n'
                        'print(commit_tickets(["T1", "T2"]))\nprint(commit_tickets(["T7"]))\n'
                        'print(accept("T1"))')),
            ("page written", do("reject", ticket="T1", why="There is no wave on state.")),
            ("wave is on state now", do("accept", ticket="t1")),
            ("", python('print(create_ticket("creative", "Cat sprite", "One cat.", "it is in assets"))\n'
                        'print(create_ticket("creative", "Rat sprite", "One rat.", "it is in assets"))\n'
                        'print(commit_tickets(["T3", "T4"]))\nprint(wait())')),
            ("art is under way", held_until(lambda: "creative-T3" in live() and any(w.startswith("ux-T2") for w in box["model"].seen),
                                            do("send_message", to="ux", text="How is the HUD?"))),
            ("hud spec written", do("look_test", js="return window.__game.state.wave")),
            ("", python('print(accept("T2"))\nprint(create_ticket("ux", "Oops", "Not ux work.", "x"))\n'
                        'print(reject("T5", "Mine by mistake."))\nprint(tickets())')),
            ("", held_until(lambda: not any(w.startswith("ux") for w in box["team"].workers),
                            do("end_run", summary="wave 1 is on the screen"))),
        ],
        "engineering": [
            ("milestone one", do("propose", text="One page, state on window.__game.")),
            ("what do I need to know", do("send_message", to="engineering-T1-1", text="Write index.html with a canvas.")),
            ("Message from engineering-T1-2", "Put wave on state."),
            ("used all 3 of its turns", python(f"print(write_file(path='index.html', content={PAGE!r}))\n"
                                               "print(play(js='return window.__game.state.wave', seconds=5))\n"
                                               "print(screenshot('return 1'), screenshot('return 2'))")),
            ("", python('print(deliver("T1", "wave is on state now"))\nprint(propose("Next, a second map."))')),
        ],
        "engineering-T1-1": [
            ("", python('print(write_file(path="index.html", content="draft"))\n'
                        'print(write_file(path="design/creative/style.md", content="mine now"))\n'
                        'print(generate_media(id="cat", kind="sprite", subject="a cat", style="flat"))\n'
                        'print(git(\'add --all && git commit -m "the draft page"\'))')),
            ("", do("finish", report="page written")),
        ],
        "engineering-T1-2": [("", python("print(list_files())"))] * 3,
        "ux": [
            ("milestone one", do("propose", text="A HUD over the play space.")),
            ("The HUD", python('print(write_file(path="design/ux/hud.md", content="Lives top left."))\n'
                               'print(write_file(path="index.html", content="mine now"))\n'
                               'print(write_file(path="design/ux/mock/hud.html", content="<body style=background:#234><b>LIVES 3</b>"))\n'
                               'print(write_file(path="data/strings.json", content=\'{"hud.lives": "LIVES"}\'))\n'
                               'print(write_file(path="data/strings.js", content="export default 1"))\n'
                               'print(edit_file(path="data/cats.json", old_text="[]", new_text=\'["Biscuit"]\'))\n'
                               'print(mock("design/ux/mock/hud.html"), mock("design/ux/mock/none.html"), mock("index.html"))')),
            ("", do("blind_test", js="")),
            ("", python("print(wait())")),
            ("How is the HUD?", do("deliver", ticket="T2", report="hud spec written")),
        ],
        "ux-T2": [("", held_until(lambda: box["team"].ticket("T2")["status"] == "accepted"))],
        "creative-T3": [("", held_until(lambda: box["team"].over()))],
        "creative": [
            ("milestone one", python('print(write_file(path="data/cats.json", content="[]"))\n'
                                     'print(propose("The docks at night."))')),
            ("Message from creative-T3", python('print(send_message("creative-T3-4", "One cat, flat colours."))\n'
                                                'print(send_message("ux-T2-9", "x"))\n'
                                                'print(send_message("director", "art is under way"))')),
        ],
    })
    box["team"], box["model"] = team, model
    team.work(deadline(team))
    root = game_dir(team.run_dir)

    assert team.ended == {"by": "director", "summary": "wave 1 is on the screen"}
    assert (root / "index.html").read_text() == PAGE
    assert (root / "design/ux/hud.md").read_text() == "Lives top left."
    assert not (root / "design/creative/style.md").exists()

    opened = model.seen["director"][0][1]["content"]
    assert all(part in opened for part in ("cats defend a fish market", "Cats guard the stalls.", "engineering:\nA canvas page.",
                                           "ux:\nA title screen.", "Message from creative:\nThe premise is in."))
    assert "cats defend a fish market" in model.seen["creative"][0][1]["content"]
    assert "A canvas page." not in said(team, "creative")
    assert "Cats guard the stalls." in model.seen["ux"][0][1]["content"]
    system = model.seen["director"][0][0]["content"]
    assert "create_ticket(to, title, what, done, after=[], milestone=None)" in system and "commit_tickets(tickets)" in system and "{calls}" not in system
    assert "deliver(ticket, report)" in model.seen["ux"][0][0]["content"]
    assert "create_ticket" not in model.seen["ux"][0][0]["content"] and "blind_test(js, new_player=False)" in model.seen["ux"][0][0]["content"]
    assert [s["function"]["name"] for s in lab.SCHEMAS] == ["python"]

    director = said(team, "director")
    turns = [json.loads(line) for line in (team.out / "turns" / "director.jsonl").read_text().splitlines()]
    assert ("creative:\nThe docks at night.\n\nengineering:\nOne page, state on "
            "window.__game.\n\nux:\nA HUD over the play space.") in director
    assert "There is no lead called 'product'" in director
    batch = next(str(m["content"]) for row in turns for m in row["added"] if "Ticket T1 is in the backlog for milestone 1." in str(m["content"]))
    assert all(line in batch for line in ("Committed: T1, T2. Each starts when the tickets it comes after are accepted.",
                                          "Planning is finished. After this program you start fresh",
                                          "Nothing was committed. Not in the backlog: T7.",
                                          "There is no ticket T9, so nothing was made.",
                                          "; its lead has not delivered it, and has been told you want to accept it."))
    assert "The director tried to accept ticket T1 (A page that runs), but you have not delivered it." in said(team, "engineering")
    assert "Ticket T5 is withdrawn." in director
    assert team.seats["ux"].notices == ["The director accepted ticket T2 (The HUD)."]
    assert "The worker on ticket T1 (A page that runs), for the engineering lead, has finished and reports:\n\npage written" in director
    assert "The engineering lead says ticket T1 (A page that runs) is ready:\n\nwave is on state now" in director
    assert "Finished when: state.wave reads 1\n\n[0.0 of the studio's 48 hours are used.]" in director
    assert "The engineering lead proposes:\n\nNext, a second map." in director
    assert 'They said:\n\nGive the route' in director
    assert ("T1 [accepted] milestone 1, engineering: A page that runs\nT2 [accepted] milestone 1, ux: The HUD (after T1)\n"
            "T3 [working] milestone 1, creative: Cat sprite\nT4 [given] milestone 1, creative: Rat sprite\n"
            "T5 [withdrawn] milestone 1, ux: Oops") in director
    planned = next(m for m in model.seen["director"] if "Planning is finished and building starts now" in m[1]["content"])
    assert len(planned) == 2 and "What should milestone one hold?" not in json.dumps(planned)
    assert "design/director/plan.md" in planned[1]["content"] and "page written" in planned[1]["content"]
    waited = next(i for i, row in enumerate(turns) if "print(wait())" in json.dumps(row["added"]))
    assert "art is under way" in "".join(turns[waited + 1]["told"])

    engineering = said(team, "engineering") + "\n\n".join(team.seats["engineering"].notices)
    assert "What should milestone one hold?" in engineering
    assert "creative:\nThe docks at night." in engineering
    assert ("Message from engineering-T1-1:\nHey, I picked up ticket T1 (A page that runs), what do I need to know "
            "for it?") in engineering
    assert ("The worker on ticket T1 (A page that runs) has finished. Its report has gone to the director, who checks "
            "it; you do not need to:\n\npage written") in engineering
    assert "The director sent ticket T1 (A page that runs) back:\n\nThere is no wave on state." in engineering
    assert "'result': 1" in engineering
    assert "The director accepted ticket T1 (A page that runs)." in engineering
    told = [json.loads(line)["told"] for line in (team.out / "turns" / "engineering.jsonl").read_text().splitlines()]
    notices = ("The director accepted ticket T1 (A page that runs).",
               "The worker on ticket T1 (A page that runs) has finished. Its report has gone to the director, who checks "
               "it; you do not need to:\n\npage written")
    for words in told:
        left = "\n\n".join(words)
        for notice in notices:
            left = left.replace(notice, "")
        assert not words or left.strip()
    pictures = [m for m in team.seats["engineering"].cursor.history if "image" in m]
    assert [m["content"] for m in pictures] == ["What screenshot shows:"] * 2
    assert len({m["image"] for m in pictures}) == 2 and all(Path(m["image"]).exists() for m in pictures)
    after = next(messages for messages in model.seen["engineering"] if isinstance(messages[-1]["content"], list))
    assert [type(m["content"]) for m in after[-2:]] == [list, list]
    looked = [m["content"] for m in team.seats["ux"].cursor.history if m["role"] == "user"]
    assert any(c.startswith("A first-time player was shown this screen") for c in looked) and "What blind_test shows:" in looked

    first = model.seen["engineering-T1-1"][0]
    assert len(first) == 2 and first[1]["content"].startswith(
        "Ticket T1: A page that runs\n\nindex.html with window.__game.state.wave.\n\nFinished when: state.wave reads 1"
        "\n\nWhat is in the project now (path, bytes):\n\n")
    assert first[1]["content"].endswith("You asked your lead what you need to know for it. The answer:\n\n"
                                        "Message from engineering:\nWrite index.html with a canvas.")
    assert "design/creative/premise.md  22" in first[1]["content"] and "three.module.js" not in first[1]["content"]
    assert "design/engineering/checks/" in first[0]["content"] and "{lead}" not in first[0]["content"]
    history = team.git("test", [["log", "--format=%an|%s"]]).splitlines()
    assert history == ["ux|T2 ready: The HUD", "engineering|T1 ready: A page that runs", "engineering-T1-1|the draft page"]
    assert "index.html" in model.seen["engineering-T1-2"][0][1]["content"].split("The last commits:")[0]
    assert "milestone one" not in json.dumps(model.seen["engineering-T1-1"])
    assert "git(args)" in first[0]["content"] and "finish(report)" in first[0]["content"]
    assert "create_ticket" not in first[0]["content"] and "screenshot" not in first[0]["content"]
    worker = said(team, "engineering-T1-1")
    assert "design/creative/style.md is creative's file" in worker
    assert "generate_media is creative's to call" in worker
    assert "the draft page" in worker
    second = model.seen["engineering-T1-2"]
    assert len(second) == 3 and ("Finished when: state.wave reads 1\n\nThe director sent this ticket back once already, "
                                 "with what they saw:\n\nThere is no wave on state.\n\nWhat is in the project now") in second[0][1]["content"]
    assert second[0][1]["content"].endswith("The answer:\n\nMessage from engineering:\nPut wave on state.")

    ux = said(team, "ux")
    assert "The director has given you ticket T2: The HUD" in ux and "index.html is engineering's file" in ux
    assert "I can press start." in ux and "The worker on ticket T2" not in ux
    assert (root / "data/strings.json").read_text() == '{"hud.lives": "LIVES"}' and not (root / "data/strings.js").exists()
    assert "data/strings.js was not written. Files in data/ are JSON the game loads" in ux
    assert (root / "data/cats.json").read_text() == '["Biscuit"]' and "data/ is shared by the three leads" in model.seen["ux"][0][0]["content"]
    assert "data/done.json was not written. data/ belongs to the three leads" in director
    assert "The picture of design/ux/mock/hud.html is saved as design/ux/mock/hud.png. Errors on the page: none." in ux
    assert "There is no .html page at design/ux/mock/none.html" in ux and "index.html is engineering's file" in ux
    assert (root / "design/ux/mock/hud.png").stat().st_size > 1000 and "What mock shows:" in looked
    assert "mock(path)" in model.seen["ux"][0][0]["content"] and "mock(path)" not in model.seen["engineering"][0][0]["content"]
    assert "view_image(path)" in first[0]["content"]
    assert ("The director has been told ticket T2 is ready. Your worker on ticket T2 was still running and has been "
            "stopped") in ux
    assert json.dumps(model.seen[next(w for w in model.seen if w.startswith("ux-T2"))][0]).count("Your lead had nothing to add.") == 1
    creative = said(team, "creative")
    assert "Sent to creative-T3-4." in creative and "There is nobody called 'ux-T2-9' to send to." in creative
    assert "picked up ticket T4" not in creative
    assert team.book["queued"] == [{"lead": "creative", "ticket": "T4", "back": ""}]

    assert "The director committed ticket T1 for engineering: A page that runs" in ux
    assert "The director committed ticket T1 for engineering" not in engineering
    assert "The director committed ticket T2 for ux: The HUD" in engineering and "The director committed ticket T2 for ux" not in ux
    assert "If this breaks something you own, or cannot be done as written, tell the director why." in creative

    tickets = {t["id"]: t for t in team.book["tickets"]}
    assert [t["status"] for t in tickets.values()] == ["accepted", "accepted", "working", "given", "withdrawn"]
    assert tickets["T1"]["sent_back"] == 1 and tickets["T2"]["sent_back"] == 0
    left = [json.loads(line) for line in (team.out / "workers.jsonl").read_text().splitlines()]
    assert sorted((w["name"].rsplit("-", 1)[0], w["turns"], w["report"]) for w in left if w["id"] != "T5") == [
        ("engineering-T1", 2, "page written"), ("engineering-T1", 3, None), ("ux-T2", 1, None)]

    again, _ = make(tmp_path, {})
    artist = next(iter(team.workers))
    assert again.book == team.book and list(again.workers) == [artist] and artist == "creative-T3-4"
    assert again.workers[artist].cursor.history == team.workers[artist].cursor.history
    assert again.seats["director"].cursor.history == team.seats["director"].cursor.history


def test_a_silent_lead_is_reminded_once_of_the_ticket_it_holds_and_an_idle_studio_wakes_the_director(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "TICK", 0.2)
    monkeypatch.setattr(lab, "MEETING", 0)
    team, model = make(tmp_path, {
        "director": [
            ("", do("meeting", about="What next?")),
            ("Bigger buttons.", python('print(create_ticket("creative", "A cat", "One cat.", "it is drawn"))\nprint(commit_tickets("T1"))')),
            ("nothing will happen until you act", do("end_run", summary="nothing left")),
        ],
        "ux": [
            ("What next?", do("propose", text="Bigger buttons.")),
            ("", do("send_message", to="director", text="The font is missing.")),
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
    assert director.index("Bigger buttons.") < director.index("Message from ux:\nThe font is missing.")
    assert "Message from ux" not in json.dumps(model.seen["director"][0])
    assert team.book["meeting"] is None and ticks[0] is True
    creative = said(team, "creative")
    assert creative.count("You stopped, and this is still with you:\n\nT1 [working] A cat") == 1
    assert "The worker on ticket T1 (A cat) used all 2 of its turns without finishing." in creative


def test_an_art_worker_that_asks_for_art_takes_no_turn_until_all_of_it_has_landed(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "TICK", 0.2)
    monkeypatch.setattr(lab.assets, "landed", lambda run, e: e["id"] == "cat")
    team, model = make(tmp_path, {
        "director": [
            ("", python('print(create_ticket("creative", "Two sprites", "A cat and a rat.", "both drawn"))\nprint(commit_tickets(["T1"]))')),
            ("has finished and reports:\\n\\ncat drawn", do("end_run", summary="drawn")),
        ],
        "creative": [
            ("what do I need to know", do("send_message", to="creative-T1-1", text="Draw a cat and a rat.")),
        ],
        "creative-T1": [
            ("", python("print('asked')")),
            ("Art has landed", do("finish", report="cat drawn")),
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
            ("design/director/plan.md", do("git", args='add --all && git commit -m "the plan as agreed"')),
            ("the plan as agreed", python("write_file('design/director/plan.md', 'half\\n'); print('cut short')")),
            ("cut short", python('print(git("diff --stat"))\nprint(git("restore design/director/plan.md"))\n'
                                 'print(git("log --format=%an:%s"))')),
            ("director:the plan as agreed", do("git", args='log "unclosed')),
            ("git could not read that", do("end_run", summary="restored")),
        ],
    })
    team.work(deadline(team))
    assert team.ended == {"by": "director", "summary": "restored"}
    assert (game_dir(team.run_dir) / "design/director/plan.md").read_text() == "the whole plan\n"
    assert not (game_dir(team.run_dir) / ".git").exists()


def test_a_closed_milestone_restarts_each_lead_after_its_notes_turn_and_asks_the_director_before_the_last_accept(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "TICK", 0.2)
    box = {}
    lead = lambda seat: [
        ("What should milestone one hold?", do("propose", text="Build the page.")),
        ("The director has closed the milestone", python(
            f'print(write_file(path="design/{seat}/notes.md", content="{seat} remembers the page."))\n'
            f'print(send_message(to="director", text="{seat} has a late word."))')),
        ("What does milestone two hold?", do("propose", text=f"Cats, from {seat}.")),
    ]
    team, model = make(tmp_path, {
        "director": [
            ("", do("meeting", about="What should milestone one hold?")),
            ("Build the page.", python('print(create_ticket("engineering", "A page", "index.html.", "it loads"))\n'
                                       'print(create_ticket("ux", "A title", "design/ux/title.md.", "it is written"))\n'
                                       'print(create_ticket("creative", "Cats", "Cat art.", "they are drawn", [], 2))\n'
                                       'print(commit_tickets(["T1", "T2"]))\n'
                                       'print(close_milestone("too early"))')),
            ("title written", held_until(lambda: all(box["team"].ticket(t)["status"] == "ready" for t in ("T1", "T2")), python(
                'print(accept("T1"))\nprint(accept("T2"))\n'
                'print(create_ticket("engineering", "A sound", "A click.", "it plays"))\nprint(commit_tickets(["T4"]))'))),
            ("sound written", python('print(accept("T4"))\nprint(close_milestone("The page runs. Next: cats."))\n'
                                     'print(meeting(about="Too soon?"))\n'
                                     'print(create_ticket("ux", "Early", "x", "x"))')),
            ("Milestone 2 starts now", do("meeting", about="What does milestone two hold?")),
            ("Cats, from engineering.", do("end_run", summary="two milestones")),
        ],
        "creative": lead("creative"), "engineering": lead("engineering"), "ux": lead("ux"),
        "engineering-T1": [("", python(f'print(write_file(path="index.html", content={PAGE!r}))')),
                           ("", do("finish", report="page written"))],
        "ux-T2": [("", python('print(write_file(path="design/ux/title.md", content="A title."))')),
                  ("", do("finish", report="title written"))],
        "engineering-T4": [("", do("finish", report="sound written"))],
    })
    box["team"] = team
    late = deadline(team)
    team.work(lambda: (late(), team.tick()))
    assert team.ended == {"by": "director", "summary": "two milestones"}
    assert [c["note"] for c in team.book["closed"]] == ["The page runs. Next: cats."]
    assert team.book["closing"] is None and team.book["fresh"] == []
    assert [(t["id"], t["status"], t["milestone"]) for t in team.book["tickets"]] == [
        ("T1", "accepted", 1), ("T2", "accepted", 1), ("T3", "backlog", 2), ("T4", "accepted", 1)]
    assert not any(w.startswith("creative-T3") for w in model.seen)
    before = said(team, "director")
    assert "The milestone was not closed. Still open: T1, T2." in before
    assert before.count("Every ticket is accepted and nothing is in work.") == 1
    assert "Ticket T2 is accepted.\n\nEvery ticket is accepted and nothing is in work." in before
    assert before.count("This is the last ticket still open.") == 1
    assert "Finished when: it plays\n\nThis is the last ticket still open." in before
    assert "Ticket T4 is accepted.\nThe milestone is closing." in before
    assert before.count("The milestone is closing.") == 3
    for seat in lab.SEATS:
        last = json.dumps(model.seen[seat][-1])
        assert "You are starting milestone 2 fresh" in last and "The page runs. Next: cats." in last
        assert "What should milestone one hold?" not in last
        assert "index.html" in last
    for seat in lab.LEADS:
        turns = model.seen[seat]
        noting = next(i for i, m in enumerate(turns) if "The director has closed the milestone" in json.dumps(m))
        assert "You are starting milestone 2 fresh" in json.dumps(turns[noting + 1])
        last = json.dumps(turns[-1])
        assert f"{seat} remembers the page." in last and "What does milestone two hold?" in last
        assert f"{seat} has a late word." in json.dumps(model.seen["director"][-1])
    assert "Milestone 2 starts now. Its tickets are in the backlog" in json.dumps(model.seen["director"][-1])


def test_leads_reach_each_other_only_through_a_defect_for_the_director_or_one_question_with_one_answer(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "TICK", 0.2)
    box = {}
    team, model = make(tmp_path, {
        "director": [
            ("", do("meeting", about="What next?")),
            ("reports a defect", held_until(lambda: "stopped without answering" in said(box["team"], "ux"), python(
                'print(create_ticket("engineering", "A page", "index.html.", "it loads"))\n'
                'print(commit_tickets(["T1"]))\nprint(end_run("asked and answered"))'))),
        ],
        "ux": [
            ("What next?", do("propose", text="Bigger buttons.")),
            ("Your team responded", python('print(alert_defect("index.html", "The title overlaps."))\n'
                                           'print(alert_defect("data/cats.json", "No cats."))\n'
                                           'print(alert_defect("index.html", ""))\n'
                                           'print(request_information("creative", "What colour is the cat?"))\n'
                                           'print(request_information("ux", "Who am I?"))\n'
                                           'print(send_message("engineering", "hello"))')),
            ("answers your question", do("request_information", lead="engineering", question="Where is the HUD?")),
        ],
        "creative": [("What next?", do("propose", text="Cats.")), ("asks you one question", "Orange.")],
        "engineering": [("What next?", do("propose", text="A page.")), ("asks you one question", python("print(wait())"))],
    })
    box["team"] = team
    late = deadline(team)
    team.work(lambda: (late(), team.tick()))
    assert team.ended == {"by": "director", "summary": "asked and answered"}
    posts = [json.loads(line) for line in (team.out / "messages.jsonl").read_text().splitlines()]
    sent = lambda a, b: [m["text"] for m in posts if (m["from"], m["to"]) == (a, b)]
    assert sent("ux", "director") == [
        "The ux lead reports a defect in index.html, which engineering owns:\n\nThe title overlaps.",
        "The ux lead reports a defect in data/cats.json, which every lead owns:\n\nNo cats.",
        "Message from ux, written to engineering:\nhello"]
    assert sent("ux", "creative") == ["The ux lead asks you one question. Answer in words, with no tool call, and your "
                                      "answer goes back to them:\n\nWhat colour is the cat?"]
    assert sent("creative", "ux") == ["The creative lead answers your question:\n\nOrange."]
    assert [m[:38] for m in sent("ux", "engineering")] == ["The ux lead asks you one question. Ans"]
    assert sent("engineering", "ux") == ["The engineering lead stopped without answering your question:\n\nWhere is the HUD?"]
    ux = said(team, "ux")
    assert "A defect needs the file it is in and what you saw. Nothing was sent." in ux
    assert "There is no other lead called 'ux'." in ux
    assert "Leads do not message each other. This went to the director, who decides what engineering is asked to do." in ux
    assert team.book["questions"] == []
    created = "The director committed ticket T1 for engineering: A page"
    assert [n[:len(created)] for n in team.seats["creative"].notices] == [created]
    assert [n[:len(created)] for n in team.seats["ux"].notices] == [created]
