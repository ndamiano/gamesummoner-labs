"""The bible-first chain with an interview between the bible and the minimum, a private run on
Flash-Next. The bible's author (pitcher.txt, holding the bible it wrote) is interviewed by a
designer (interrogator.txt, holding the ask, the decisions and the bible) for the concept's slots,
a round at a time, until the designer writes INTERVIEW OVER; the minimum (minimum.txt) is written
from the bible and the rulings. A label's decisions.txt and bible.md are kept if they are already
in its folder, so a run can differ from a bible-first run only after the bible. The bible prompt,
the process planner and the staged build are bible-first's. With --blind the designer has not read
the bible (opening_blind.txt, interrogator_blind.txt, pitcher_blind.txt) and each question carries
its guess at the ordinary thing instead of a pick from the bible. `plan` stops after stages.json so the
interview and the minimum can be read; `build` kicks the build off on the run in run.txt.
usage: build.py plan|build <label> [--blind]"""
import importlib.util
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIBLE = HERE.parent / "bible-first"
_spec = importlib.util.spec_from_file_location("bible_first", BIBLE / "build.py")
bible_first = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bible_first)

import tiers
from config import llm_models
from llm_clients.connector import get_connector
from llm_clients.message_builder import MessageBuilder
from maestro.codegen import design, stages
from maestro.codegen.run import create_run, open_ask, set_prompt
from maestro.codegen.staging import spec_path
from maestro.state import RunState
from tools.execution_context import run_scope

ROUNDS = 5
OVER = "INTERVIEW OVER"
BLIND = "--blind" in sys.argv


def fill(path, **slots):
    text = path.read_text(encoding="utf-8")
    for key, value in slots.items():
        text = text.replace("{" + key + "}", value)
    return text.strip()


def turn(role, text):
    return {"role": role, "content": text}


def say(system, turns):
    conn = get_connector(llm_models.seat("design", True))
    for _ in range(2):
        text = design._reply_text(conn.generate_with_tools(
            MessageBuilder(system).extend(turns).build(), [], max_tokens=design.MAX_TOKENS)).strip()
        if text:
            return text
    raise SystemExit("the model came back empty twice")


def kept(path, make):
    if not path.exists():
        path.write_text(make() + "\n", encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def interview(source, ask, state, written, bible):
    arm = "_blind" if BLIND else ""
    interrogator, pitcher = fill(HERE / f"interrogator{arm}.txt"), fill(HERE / f"pitcher{arm}.txt")
    mine = [turn("user", fill(HERE / f"opening{arm}.txt", ask=ask, state=state, bible=bible))]
    theirs = [turn("user", written), turn("assistant", bible)]
    log = ["# The interview", ""]
    for n in range(1, ROUNDS + 1):
        asked = say(interrogator, mine)
        mine.append(turn("assistant", asked))
        log += [f"## Round {n}", "", "### Interrogator", "", asked, ""]
        (source / "interview.md").write_text("\n".join(log), encoding="utf-8")
        tiers.log(f"round {n}, interrogator:\n{asked}")
        if OVER in asked:
            return asked.replace(OVER, "").strip()
        theirs.append(turn("user", asked))
        answered = say(pitcher, theirs)
        theirs.append(turn("assistant", answered))
        mine.append(turn("user", answered))
        log += ["### Pitcher", "", answered, ""]
        (source / "interview.md").write_text("\n".join(log), encoding="utf-8")
        tiers.log(f"round {n}, pitcher:\n{answered}")
    raise SystemExit(f"the interview did not end in {ROUNDS} rounds")


def plan(source):
    ask = (source / "ask.txt").read_text(encoding="utf-8").strip()
    run = create_run(tiers.store.list_users()[0].id, private=True)
    tiers.games.charge_game(run, 0, 3 * tiers.MICROS_PER_CREDIT)
    open_ask(run, ask)
    (source / "run.txt").write_text(run + "\n", encoding="utf-8")
    run_dir = RunState(run).run_dir
    tiers.log(f"run {run}: {ask}")
    services = tiers.Services(source)
    services.ensure()
    build_id = tiers.games.create_build(run, kind="design")
    tiers.games.build_started(build_id)
    try:
        with run_scope(run, build_id):
            state = kept(source / "decisions.txt", lambda: design.tiered_state(design._decide(ask)))
            written = fill(BIBLE / "bible.txt", ask=ask, state=state)
            bible = kept(source / "bible.md", lambda: say(design._SYSTEM, [turn("user", written)]))
            rulings = interview(source, ask, state, written, bible)
            (source / "rulings.md").write_text(rulings + "\n", encoding="utf-8")
            minimum = say(design._SYSTEM, [turn("user", fill(
                HERE / "minimum.txt", ask=ask, state=state, bible=bible, rulings=rulings))])
            (source / "minimum.md").write_text(minimum + "\n", encoding="utf-8")
            tiers.log(f"minimum:\n{minimum}")
            concept, built = minimum.split("# 2. HOW IT IS BUILT", 1)
            spec = (f"{concept.strip()}\n\n# 1. DECISIONS\n\n{state}\n\n# 2. HOW IT IS BUILT\n{built.rstrip()}"
                    f"\n\n# 3. THE GAME WE WANT\n\n{bible}\n")
            (source / "design.md").write_text(spec, encoding="utf-8")
            asking = (BIBLE / "plan_process.txt").read_text(encoding="utf-8").format(
                ask=ask, budget=stages.PLAN_BUDGET, design=spec)
            for attempt in range(3):
                text = say(bible_first.PLAN_SYSTEM, [turn("user", asking)])
                (source / f"plan-raw-{attempt}.txt").write_text(text, encoding="utf-8")
                try:
                    parsed = stages.parse(text)
                    break
                except (ValueError, KeyError) as e:
                    tiers.log(f"plan attempt {attempt} did not parse: {e!r}")
            else:
                raise SystemExit("the plan did not parse three times")
            cut = [{"name": s["name"].strip().lower(), "stage": s["stage"].strip(), "done": s["done"].strip(),
                    "reads": stages.match_reads(s.get("reads") or [], spec)} for s in parsed]
        tiers.games.build_finished(build_id, "succeeded", steps=4)
    except BaseException:
        tiers.games.build_finished(build_id, "failed", steps=4)
        services.stop()
        raise
    plan = {"stages": cut, "budgets": stages.budgets(len(cut)), "attempts": {}, "before": {}}
    (source / stages.PLAN_FILE).write_text(json.dumps(plan, indent=1, ensure_ascii=False), encoding="utf-8")
    shutil.copy2(source / "design.md", spec_path(run_dir))
    stages._save(run_dir, plan)
    set_prompt(run, design._request(ask))
    services.stop()
    tiers.log(f"{len(cut)} stages: " + " · ".join(s["name"] for s in cut))
    for i, s in enumerate(cut, 1):
        tiers.log(f"{i:2d}. {s['name']}: {s['stage']}\n    done: {s['done']}\n    reads: {s['reads']}")


if __name__ == "__main__":
    {"plan": plan, "build": bible_first.build}[sys.argv[1]](HERE / sys.argv[2])
