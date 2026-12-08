"""The team loop driven by a scripted model: no GPU, no run, no jobs. Real tools, real files, a real page."""
import json
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import team as lab
from maestro.codegen.staging import game_dir, seed_vendor

PAGE = ('<canvas id=c width=320 height=180></canvas><script>const x = document.getElementById("c").getContext("2d");'
        'x.fillStyle = "#c33"; x.fillRect(0, 0, 320, 180); window.__game = {state: {wave: 1}};</script>')


def call(name, **args):
    return {"function": {"name": name, "arguments": json.dumps(args)}}


def python(code):
    return call("python", code=code)


class Scripted:
    def __init__(self, script):
        self.script, self.seen = script, {seat: [] for seat in script}

    def __call__(self, seat, messages, schemas, cap):
        self.seen.setdefault(seat, []).append(messages)
        if seat == "blind":
            return {"choices": [{"message": {"content": f"I can press start, page {len(self.seen[seat])}."}}]}
        calls = self.script[seat].pop(0) if self.script[seat] else [call("wait")]
        message = {"content": "", "tool_calls": calls} if isinstance(calls, list) else {"content": calls}
        size = sum(len(m["content"]) if isinstance(m["content"], str) else 3000 for m in messages)
        return {"choices": [{"message": message}], "usage": {"prompt_tokens": size // 3}}


def make(tmp_path, script, ctx=131072):
    out = tmp_path / "label"
    out.mkdir(exist_ok=True)
    (out / "ask.txt").write_text("a tower defense game where cats defend a fish market\n")
    state = types.SimpleNamespace(run_id="dryrun", run_dir=tmp_path / "run")
    game_dir(state.run_dir).mkdir(parents=True, exist_ok=True)
    seed_vendor(state.run_dir)
    model = Scripted(script)
    return lab.Team(out, state, "drybuild", ask=model, ctx=ctx), model


def said(team, seat):
    rows = [json.loads(line) for line in (team.out / "turns" / f"{seat}.jsonl").read_text().splitlines()]
    return "\n".join(part for row in rows for part in [*row["told"], *(str(m["content"]) for m in row["added"])])


def test_three_seats_make_a_game_through_owned_files_messages_and_a_screenshot(tmp_path):
    team, model = make(tmp_path, {
        "creative": [
            [python('print(write_file(path="design/creative/premise.md", content="Night shift at the docks."))\n'
                    'print(write_file(path="index.html", content="mine now"))')],
            [call("send_message", to="product", text="Premise is in design/creative/premise.md.")],
            "I will wait for product now.",
            [call("wait")],
        ],
        "product": [
            [python('print(write_file(path="design/product/done.md", content="state.wave reaches 1"))\n'
                    'print(generate_media(id="cat", kind="sprite", subject="a cat", style="flat"))\n'
                    'print(compose_world(description="a dock"))')],
            [call("send_message", to="engineering", text="Ticket 1: a page with window.__game.state.wave."),
             call("send_message", to="creative", text="second call, must not run")],
            [call("wait")],
            [call("blind_test", js="")],
            [call("blind_test", js="window.__game.state.wave = 2")],
            [call("screenshot", js="return window.__game.state.wave")],
            [call("view_image", path="index.html")],
            [call("end_run", summary="wave 1 is on the screen")],
        ],
        "engineering": [
            [python(f"print(write_file(path='index.html', content={PAGE!r}))\n"
                    "print(write_file(path='design/product/plan.md', content='mine now'))\n"
                    "print(play(js='return window.__game.state.wave', seconds=5))")],
            [call("send_message", to="product", text="Ticket 1 is ready.")],
        ],
    })
    team.work()
    root = game_dir(team.run_dir)

    assert team.ended == {"by": "product", "summary": "wave 1 is on the screen"}
    assert (root / "index.html").read_text() == PAGE
    assert (root / "design/creative/premise.md").read_text() == "Night shift at the docks."
    assert (root / "design/product/done.md").read_text() == "state.wave reaches 1"
    assert not (root / "design/product/plan.md").exists()

    assert "index.html is engineering's file" in said(team, "creative")
    assert "That reply carried no tool call" in said(team, "creative")
    assert "generate_media is creative's to call" in said(team, "product")
    assert "compose_world is engineering's to call" in said(team, "product")
    assert "Only the first tool call ran; the other 1 did not" in said(team, "product")
    assert "There is no tool called view_image" in said(team, "product")
    assert "design/product/plan.md is product's file" in said(team, "engineering")
    assert "'result': 1" in said(team, "engineering")

    sent = [json.loads(line) for line in (team.out / "messages.jsonl").read_text().splitlines()]
    assert [(m["from"], m["to"]) for m in sent] == [
        ("creative", "product"), ("product", "engineering"), ("engineering", "product")]

    first = {seat: model.seen[seat][0] for seat in lab.SEATS}
    assert "pitch your premises" in first["creative"][1]["content"]
    assert "Message from creative:\nPremise is in" in first["product"][1]["content"]
    assert "Message from product:\nTicket 1" in first["engineering"][1]["content"]
    assert "generate_media(id, kind" in first["creative"][0]["content"]
    assert "generate_media(id, kind" not in first["engineering"][0]["content"]

    looked = model.seen["product"][-2]
    picture = [m for m in looked if isinstance(m["content"], list)]
    assert len(picture) == 2 and sum("(no longer shown)" in str(m["content"]) for m in looked) == 1
    assert picture[1]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")
    assert '"result": 1' in said(team, "product")
    assert all("image" not in m for messages in model.seen["product"] for m in messages)

    first_page, second_page = model.seen["blind"]
    assert [m["role"] for m in second_page] == ["user", "assistant", "user"]
    assert first_page[0]["content"][0]["text"] == "What can the player do on this page?"
    assert second_page[1]["content"] == "I can press start, page 1."
    assert second_page[2]["content"][1]["image_url"]["url"].startswith("data:image/png;base64,")
    assert "page 2 of what they have seen" in said(team, "product") and "I can press start, page 2." in said(team, "product")
    assert "48 hours" in model.seen["product"][0][0]["content"]
    assert "Ticket 1 is ready.\n\n[0.0 of the team's 48 hours are used.]" in said(team, "product")

    again, _ = make(tmp_path, {seat: [] for seat in lab.SEATS})
    assert {s: seat.cursor.turn for s, seat in again.seats.items()} == {s: seat.cursor.turn for s, seat in team.seats.items()}
    assert again.seats["product"].cursor.history == team.seats["product"].cursor.history
    assert isinstance(again.seats["creative"].waiting, str)


def test_a_compacted_seat_is_shown_its_notes_and_idle_seats_wake_product(tmp_path):
    reads = [[python("print(read_file(path='big.txt'))")] for _ in range(12)]
    team, model = make(tmp_path, {"creative": [], "product": [], "engineering": [
        [python("write_file(path='design/engineering/notes.md', content='The grid is 12 by 8.')\n"
                "write_file(path='big.txt', content='fish ' * 12000)")], *reads]}, ctx=40000)
    engineering = team.seats["engineering"]
    engineering.waiting = False
    ticks = []

    def watch():
        if all(seat.waiting for seat in team.seats.values()):
            ticks.append(team.tick())
            if len(ticks) > 1 or model.seen["product"]:
                team.end("test", "enough")

    lab.TICK = 0.2
    team.work(watch)
    assert engineering.cursor.compacted >= 1
    assert "Your notes, design/engineering/notes.md, as they stand:]\n\nThe grid is 12 by 8." in said(team, "engineering")
    last = model.seen["engineering"][-1]
    answered = {m["tool_call_id"] for m in last if m["role"] == "tool"}
    assert answered == {tc["id"] for m in last for tc in m.get("tool_calls") or []}
    assert ticks[0] is True
    assert "Every seat is waiting" in model.seen["product"][0][1]["content"]
