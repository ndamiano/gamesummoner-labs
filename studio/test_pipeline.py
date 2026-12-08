"""The pipeline driven by a scripted model: no GPU, no run, no jobs. Real tools, real files, a real page."""
import json
import shutil
import sys
import types
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pipeline as lab
import tidy
from maestro.codegen.staging import game_dir, seed_vendor

LIVE = ('<canvas id=c width=320 height=180></canvas><script>window.__game = {state: {wave: 1}, step(ms) {}};'
        'addEventListener("keydown", () => { window.__game.state.wave += 1; });</script>')
DEAD = '<canvas id=c width=320 height=180></canvas><script>window.__game = {state: {wave: 1}, step(ms) {}};</script>'
PASSES = "import test from 'node:test';\nimport assert from 'node:assert';\ntest('a wave', () => assert.equal(1, 1));\n"
FAILS = PASSES.replace('1, 1', '1, 2')
CUT = "Let me write the code. Here it is. "
PLAN = [{"name": "One stall", "player_can": "place a cat"}, {"name": "A market", "player_can": "play three waves"}]


def write(path, content):
    return f"print(write_file(path={path!r}, content={content if isinstance(content, str) else json.dumps(content)!r}))"


def tickets(lead, rows, n=1):
    folder = f"design/{lead}/tickets-m{n}"
    return "\n".join(write(f"{folder}/{i:02d}.json", row) for i, row in enumerate(rows, 1)) if rows else write(f"{folder}/none.json", {})


class Scripted:
    """Each step has its replies in order: a reply that starts with `print(` is a program, anything else is words with no call. A step with nothing left says done."""

    def __init__(self, script):
        self.script, self.seen, self.order = script, {}, []

    def __call__(self, who, messages, schemas, cap):
        self.seen.setdefault(who, []).append(messages)
        if who not in self.order:
            self.order.append(who)
        reply = self.script[who].pop(0) if self.script.get(who) else "done"
        calls = [{"function": {"name": "python", "arguments": json.dumps({"code": reply})}}] if reply.startswith("print(") else []
        spent = cap if reply == CUT else 10
        return {"choices": [{"message": {"content": "" if calls else reply, "tool_calls": calls}}],
                "usage": {"prompt_tokens": 1000, "completion_tokens": spent}}

    def told(self, who):
        return "\n".join(m["content"] for m in self.seen[who][-1] if m["role"] == "user" and isinstance(m["content"], str))


def make(tmp_path, script, **hooks):
    out = tmp_path / "label"
    out.mkdir(exist_ok=True)
    (out / "ask.txt").write_text("a tower defense game where cats defend a fish market\n")
    state = types.SimpleNamespace(run_id="dryrun", run_dir=tmp_path / "run")
    game_dir(state.run_dir).mkdir(parents=True, exist_ok=True)
    if not (game_dir(state.run_dir) / "lib").exists():
        seed_vendor(state.run_dir)
        shutil.copytree(lab.lab.GUIDES, game_dir(state.run_dir) / "docs" / "guides")
    model = Scripted(script)
    line = lab.Line(out, state, "drybuild", model, 131072, **hooks)
    line.renders = set
    return line, model


def opened_with(model, who):
    return model.seen[who][0][1]["content"]


def test_a_prompt_becomes_a_milestone_served_before_its_review_and_again_after_its_fixes_and_stops_at_the_money(tmp_path):
    served = []

    def watch(name):
        if name.startswith("m2"):
            raise lab.Over("stopped at $3.00 spent")
    line, model = make(tmp_path, {
        "premise": ["done", write("design/creative/premise.md", "Cats guard the stalls.")],
        "plan": [write("design/director/plan.json", "not json"), "done", write("design/director/plan.json", PLAN)],
        "m1-creative-lead": [tickets("creative", []) + "\nprint(generate_media(id='cat', kind='sprite', subject='a cat', style='flat'))"],
        "m1-ux-lead": [tickets("ux", [{"title": "Controls", "what": "Say what each key does.", "done": "controls.md lists them"}])],
        "m1-engineering-lead": [tickets("engineering", [{"title": "The page", "what": "index.html with a wave.", "done": "wave goes up on a key"}])],
        "T1": [write("design/ux/controls.md", "Any key sends a wave.") + "\n" + write("index.html", "not mine"), "controls written"],
        "T2": [write("index.html", LIVE), "the page is written",
               write("tests/T2.test.js", PASSES), "checked"],
        "m1-review": [write("design/director/review-m1.json", [{"discipline": "art", "what": "x"}]), "done",
                      write("design/director/review-m1.json", [{"discipline": "ux", "what": "Nothing says which key."},
                                                               {"discipline": "engineering", "what": "The wave is never drawn."}])],
        "T3": [write("design/ux/controls.md", "Press any key to send a wave. The title says so."), "said which key"],
        "T4": [write("tests/T4.test.js", PASSES), "drawn"],
    }, watch=watch, serve=lambda tag: served.append((tag, (game_dir(tmp_path / "run") / "design/ux/controls.md").read_text())))
    line.work_through()

    assert line.ended == {"by": "budget", "summary": "stopped at $3.00 spent"}
    assert model.order == ["premise", "plan", "m1-creative-lead", "m1-ux-lead", "T1", "m1-engineering-lead", "T2", "m1-review", "T3", "T4"]
    assert line.book["plan"] == PLAN
    assert [(t["id"], t["lead"], t["kind"], t["status"]) for t in line.book["tickets"]] == [
        ("T1", "ux", "planned", "done"), ("T2", "engineering", "planned", "done"), ("T3", "ux", "fix", "done"), ("T4", "engineering", "fix", "done")]
    assert [(m["n"], m["closed"]) for m in line.book["milestones"]] == [(1, True)]
    assert served == [("", "Any key sends a wave."), ("", "Press any key to send a wave. The title says so.")]
    assert line.book["served"] == 1

    assert "design/creative/premise.md is not written" in model.told("premise")
    assert "it is not JSON" in model.told("plan")
    assert "a tower defense game" in opened_with(model, "premise") and "a tower defense game" not in opened_with(model, "plan")
    assert "Cats guard the stalls." in opened_with(model, "plan")
    assert "Art is made by a worker on a ticket" in json.dumps(model.seen["m1-creative-lead"][-1])
    leading = opened_with(model, "m1-engineering-lead")
    assert "1. One stall: place a cat" in leading and "design/ux/controls.md" in leading and "milestone 1, One stall" in leading
    assert "belongs to design/ux" not in model.told("T1") and "index.html" not in (game_dir(tmp_path / "run") / "design/ux/controls.md").read_text()
    assert (game_dir(tmp_path / "run") / "index.html").read_text() == LIVE
    built = model.told("T2")
    assert "tests/T2.test.js, the tests of this ticket, is not written" in built
    assert built.count("The studio checked your work") == 1 and line.book["tickets"][1]["failed"] == ""
    assert "'art', which is not one of creative, ux, engineering" in model.told("m1-review")
    assert "Nothing says which key." in opened_with(model, "T3") and "never drawn" not in opened_with(model, "T3")
    fix = opened_with(model, "T4")
    assert "The wave is never drawn." in fix and "design/ux/controls.md" in fix.split("These files of theirs changed")[1]
    assert "review" not in opened_with(model, "T2")
    assert "T2: The page" in line.git("harness", [["log", "--oneline"]]) and "milestone 1" in line.git("harness", [["log", "--oneline", "-1"]])


def test_a_game_that_does_not_start_is_repaired_twice_then_left_unserved_and_a_resumed_run_asks_nothing_twice(tmp_path):
    served = []
    script = {
        "premise": [write("design/creative/premise.md", "Cats guard the stalls.")],
        "plan": [write("design/director/plan.json", PLAN[:1])],
        "m1-creative-lead": [tickets("creative", [])],
        "m1-ux-lead": [tickets("ux", [])],
        "m1-engineering-lead": [tickets("engineering", [{"title": "The page", "what": "index.html.", "done": "it loads"}])],
        "T1": [write("index.html", DEAD) + "\n" + write("tests/T1.test.js", FAILS), "done", "done"],
        "m1-review": [write("design/director/review-m1.json", [])],
    }

    def watch(name):
        if name == "T2" and not served:
            served.append("stopped once")
            raise lab.Over("stopped by the test")
    line, model = make(tmp_path, script, watch=watch, serve=lambda tag: served.append(tag))
    line.work_through()
    assert line.ended["summary"] == "stopped by the test" and model.order[-1] == "T1"
    assert len(model.seen["T1"]) == 3 and "The tests did not pass" in line.book["tickets"][0]["failed"] and "✖ a wave" in line.book["tickets"][0]["failed"]

    line, again = make(tmp_path, script, serve=lambda tag: served.append(tag))
    line.work_through()
    assert again.order == ["T2", "T3", "m1-review"]
    assert [(t["id"], t["kind"], t["status"]) for t in line.book["tickets"]] == [("T1", "planned", "done"), ("T2", "repair", "done"), ("T3", "repair", "done")]
    assert "the game does not start" in opened_with(again, "T2")
    assert line.book["milestones"][0]["closed"] is False and "the game does not start" in line.book["milestones"][0]["failing"][0]
    assert served == ["stopped once"] and line.book["served"] is None
    assert line.ended["by"] == "harness"


def test_a_creative_worker_that_asks_for_art_takes_no_turn_until_it_has_landed(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "TICK", 0.05)
    pending = [{"cat"}, {"cat"}, {"cat"}]
    line, model = make(tmp_path, {"T1": ["print('asked')", "the cat is made"]})
    line.book["plan"] = PLAN[:1]
    calls = {"n": 0}

    def renders():
        calls["n"] += 1
        return set() if calls["n"] == 1 or not pending else pending.pop()
    line.renders = renders
    line.work(line.ticket(1, "creative", "planned", "A cat", "One cat.", "it is in assets"))
    assert len(model.seen["T1"]) == 2 and not pending
    assert "Art has landed:\ncat did not render" in model.told("T1")


CRATE = ('import os, bpy\nbpy.ops.wm.read_factory_settings(use_empty=True)\nbpy.ops.mesh.primitive_cube_add(size=2)\n'
         'bpy.ops.export_scene.gltf(filepath=os.environ["OUT"], export_format="GLB")\n')


def test_a_reply_with_no_call_that_ran_to_its_token_limit_is_asked_again_and_is_not_the_report(tmp_path):
    def watch(name):
        if name == "plan":
            raise lab.Over("stopped by the test")
    line, model = make(tmp_path, {"premise": [write("design/creative/premise.md", "Cats guard the stalls."), CUT, "the premise is written"]}, watch=watch)
    line.work_through()
    assert len(model.seen["premise"]) == 3 and CUT not in json.dumps(model.seen["premise"][-1])
    assert "premise" in line.book["done"] and "the premise" in line.git("harness", [["log", "--oneline", "-1"]])


def test_a_creative_worker_runs_a_blender_script_into_assets_and_is_told_and_shown_the_model_and_a_lead_is_not(tmp_path):
    def watch(name):
        if name == "m1-ux-lead":
            raise lab.Over("stopped by the test")
    crate = [{"title": "A crate", "what": "Model the crate.", "done": "assets/crate.glb exists"}]
    line, model = make(tmp_path, {
        "premise": [write("design/creative/premise.md", "Cats guard the stalls.")],
        "plan": [write("design/director/plan.json", PLAN[:1])],
        "m1-creative-lead": [write("design/creative/crate.py", CRATE) + "\nprint(blender(script='design/creative/crate.py', out='assets/crate.glb'))",
                             tickets("creative", crate)],
        "T1": ["print(blender(script='design/creative/crate.py', out='index.glb'))\n"
               "print(blender(script='design/creative/none.py', out='assets/crate.glb'))\n"
               + write("design/creative/broken.py", "import bpy\nbpy.no_such_thing()\n")
               + "\nprint(blender(script='design/creative/broken.py', out='assets/crate.glb'))\n"
               + write("design/creative/text.py", "import os\nopen(os.environ['OUT'], 'w').write('not a model')\n")
               + "\nprint(blender(script='design/creative/text.py', out='assets/text.glb'))",
               "print(blender(script='design/creative/crate.py', out='assets/crate.glb'))",
               write("design/creative/text.glb", "not a model") + "\nprint(view_model(path='design/creative/text.glb'))\n"
               "print(view_model(path='assets/crate.glb'))\nprint(view_model(path='assets/none.glb'))\n"
               "print(view_image(path='{\"script error\": \"' + 'x' * 5000 + '.png'))\nprint(view_model(path='x' * 5000 + '.glb'))"],
    }, watch=watch)
    line.work_through()

    root = game_dir(tmp_path / "run")
    assert "Art is made by a worker on a ticket" in json.dumps(model.seen["m1-creative-lead"][-1])
    refused, made, viewed = [m["content"] for m in line_tools(model, "T1")]
    assert "`index.glb` cannot be written" in refused and "no .py file at `design/creative/none.py`" in refused
    assert "no_such_thing" in refused and not (root / "index.glb").exists()
    assert "is not a binary .glb file)" in refused and not (root / "assets/text.glb").exists()
    assert "`design/creative/text.glb` is not a binary .glb file" in viewed
    assert (root / "assets/crate.glb").read_bytes()[:4] == b"glTF"
    for said in (made, viewed):
        assert "assets/crate.glb:" in said and "skeleton: none" in said and "animations: none" in said
        assert "in three.js it is 2 wide, 2 tall, 2 deep" in said and "8 vertices" not in said and "24 vertices" in said
    assert "There is no .glb file at `assets/none.glb`" in viewed and "There is no image at" in viewed and viewed.count("There is no .glb file") == 2
    shown = [m for m in model.seen["T1"][-1] if isinstance(m["content"], list)]
    assert len(shown) == 2 and all(m["content"][0]["text"].startswith("What ") for m in shown)
    assert "assets/crate.glb" in line.git("harness", [["show", "--stat", "--oneline", "HEAD"]])


def line_tools(model, who):
    return [m for m in model.seen[who][-1] if m["role"] == "tool"]


def test_a_reminder_that_closes_the_history_after_a_tool_result_is_dropped_and_nothing_else_is():
    said = lambda *roles: [{"role": role, "content": role} for role in roles]
    closed = said("user", "assistant", "tool", "user")
    assert lab.without_reminder(closed) and [m["role"] for m in closed] == ["user", "assistant", "tool"]
    for roles in (("user",), ("user", "user"), ("user", "assistant", "user"), ("user", "assistant", "tool")):
        kept = said(*roles)
        assert not lab.without_reminder(kept) and len(kept) == len(roles)


STRIPS = [
    ("const a = 1; // one\nconst b = 2;\n", "const a = 1;\nconst b = 2;\n"),
    ("// top\n/* block\n   more */\nexport const url = 'http://x/y'; /* in line */ const c = 3;\n", "export const url = 'http://x/y';   const c = 3;\n"),
    ("const r = /\\/\\/[/*]/.test(s) ? a / b / c : `x // ${ y /* gone */ + `z /* kept */` } // kept`;\n",
     "const r = /\\/\\/[/*]/.test(s) ? a / b / c : `x // ${ y   + `z /* kept */` } // kept`;\n"),
    ("a\n\n// gone\n\n\nb\n", "a\n\nb\n"),
]


@pytest.mark.parametrize("written, left", STRIPS)
def test_comments_are_stripped_from_javascript_and_strings_templates_and_regexes_are_left_as_written(written, left):
    assert tidy.stripped(written) == left


def test_a_worker_is_told_when_its_comments_are_removed_and_a_file_over_the_limit_keeps_its_ticket_from_passing(tmp_path):
    def watch(name):
        if name == "m1-ux-lead":
            raise lab.Over("stopped by the test")
    notes = [{"title": "Notes", "what": "Write the notes.", "done": "design/creative/notes.md exists"}]
    line, model = make(tmp_path, {
        "premise": [write("design/creative/premise.md", "Cats guard the stalls.")],
        "plan": [write("design/director/plan.json", PLAN[:1])],
        "m1-creative-lead": [tickets("creative", notes)],
        "T1": [write("design/creative/wave.js", "// the wave\nexport const wave = 1; // one\n"),
               write("data/wave.json", {"_note": "why", "cats": [{"hp": 3, "_why": "three is enough"}]}),
               write("design/creative/notes.md", "word " * 8000), "the notes are written",
               write("design/creative/notes.md", "short"), "the notes are short now"],
    }, watch=watch)
    line.work_through()

    root = game_dir(tmp_path / "run")
    assert (root / "design/creative/wave.js").read_text() == "export const wave = 1;\n"
    told = model.told("T1")
    assert "they were just removed from: `design/creative/wave.js` (1 lines)" in told
    assert json.loads((root / "data/wave.json").read_text()) == {"cats": [{"hp": 3}]} and "`data/wave.json` (2 keys)" in told
    assert "These are over: `design/creative/notes.md` (40 KB)" in told
    assert "did not pass" in told and "over the 32 KB a file may be" in told
    assert line.book["tickets"][0]["failed"] == "" and (root / "design/creative/notes.md").read_text() == "short"


def test_tickets_split_across_files_are_all_worked_in_name_order_and_each_worker_starts_with_the_files_its_ticket_names(tmp_path, monkeypatch):
    monkeypatch.setattr(lab, "BRIEF_CHARS", 9000)

    def watch(name):
        if name == "T4":
            raise lab.Over("stopped by the test")
    rows = [{"title": "Rules", "what": "Code the round from design/creative/battle.md `## Damage` into src/round.js, "
                                      "after reading design/creative/roster.md, ../secret.md, lib/three.module.js and src/missing.js.",
             "done": "the round runs"},
            {"title": "Readout", "what": "Draw design/ux/readout.md.", "done": "bars show"},
            {"title": "Sound", "what": "Play design/creative/sound.md.", "done": "it sounds"}]
    line, model = make(tmp_path, {
        "premise": [write("design/creative/premise.md", "Cats guard the stalls.")],
        "plan": [write("design/director/plan.json", PLAN[:1])],
        "m1-creative-lead": [write("design/creative/battle.md", "## Damage\nMight minus guard.")
                             + "\n" + write("design/creative/roster.md", "r" * 9000) + "\n" + tickets("creative", [])],
        "m1-ux-lead": [tickets("ux", [])],
        "m1-engineering-lead": [write("design/engineering/build.md", "One module per rule.")
                                + "\n" + write("design/engineering/tickets-m1/10-sound.json", rows[2])
                                + "\n" + write("design/engineering/tickets-m1/02-readout.json", rows[1])
                                + "\n" + write("design/engineering/tickets-m1/01-rules.json", {"title": "Rules"}), "done",
                                write("design/engineering/tickets-m1/01-rules.json", rows[0])],
        "T1": ["print('x' * 70000)", "done"],
    }, watch=watch)
    (tmp_path / "run" / "secret.md").write_text("outside the project")
    line.work_through()

    assert [(t["id"], t["title"]) for t in line.book["tickets"] if t["kind"] == "planned"] == [("T1", "Rules"), ("T2", "Readout"), ("T3", "Sound")]
    assert "design/engineering/tickets-m1/01-rules.json cannot be used: it has no what, done" in model.told("m1-engineering-lead")
    opened = opened_with(model, "T1")
    assert "=== docs/guides/code.md ===" in opened and "=== design/engineering/build.md ===\nOne module per rule." in opened
    assert "=== design/creative/battle.md ===\n## Damage\nMight minus guard." in opened
    assert "outside the project" not in opened and "three.module.js ===" not in opened and "src/missing.js ===" not in opened
    assert "=== design/creative/roster.md" not in opened and "did not fit here; read them as you need them: design/creative/roster.md" in opened
    assert "=== design/engineering/build.md" not in opened_with(model, "m1-ux-lead")
    step = lab.Step(line, "T9", "engineering", "the system", "Ticket T1: Rules", worker=True, brief=line.brief(line.book["tickets"][0]))
    assert "=== design/creative/battle.md ===" in step.cursor.history[0]["content"]
    step.unbrief()
    assert step.cursor.history[0]["content"] == "Ticket T1: Rules"
    cut = model.seen["T1"][1][-1]["content"]
    assert len(cut) < lab.OUT_CHARS + 400 and "only the first 64000 are shown here" in cut
