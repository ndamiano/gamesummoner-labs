"""One public run of ask.txt through the full prod chain (design write, JEV, stage plan, staged
build) with every llm seat on the qwen4-max entry. Refuses to start unless settings put that entry
first in every seat. Starts the GPU runner for the decide and comfy queues and restarts it on a
stall. Writes run.txt and build.json here. Needs run.py up."""
import json
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tier-chain"))
import tiers
from config import llm_models
from config.settings_manager import SEATS
from maestro.codegen.run import create_run, propose_prompt

ENTRY = "qwen4-max"
GRANT_CREDITS = 4
USAGE = """select count(*), sum(billed_micros),
                  sum(json_extract(result, '$.usage.prompt_tokens')),
                  sum(json_extract(result, '$.usage.cached_tokens')),
                  sum(json_extract(result, '$.usage.completion_tokens')),
                  sum(json_extract(result, '$.usage.completion_tokens_details.reasoning_tokens'))
             from jobs where game_id = ? and queue = 'llm'"""


def usage(run):
    with sqlite3.connect(tiers.DB, uri=True, timeout=10) as conn:
        jobs, micros, prompt, cached, completion, reasoning = conn.execute(USAGE, (run,)).fetchone()
    prompt, cached = prompt or 0, cached or 0
    return {"usd": round((micros or 0) / 1e6, 3), "llm jobs": jobs, "prompt tokens": prompt,
            "cached tokens": cached, "cache hit": round(cached / prompt, 3) if prompt else None,
            "completion tokens": completion or 0, "reasoning tokens": reasoning or 0}


def main():
    elsewhere = {seat: llm_models.seat(seat, False) for seat in SEATS
                 if llm_models.seat(seat, False) != ENTRY}
    if elsewhere:
        raise SystemExit(f"a public run would not land on {ENTRY}: {elsewhere}. Put {ENTRY} first "
                         f"in every seat in settings.json and restart run.py.")
    ask = (HERE / "ask.txt").read_text(encoding="utf-8").strip()
    run = create_run(tiers.store.list_users()[0].id, private=False)
    tiers.games.charge_game(run, 0, GRANT_CREDITS * tiers.MICROS_PER_CREDIT)
    (HERE / "run.txt").write_text(run + "\n", encoding="utf-8")
    tiers.log(f"run {run}: {ask}")
    propose_prompt(ask, run)
    services = tiers.Services(HERE)
    services.ensure()
    began = time.time()
    try:
        status = tiers.wait(run, services)
        entry = {"run": run, "status": status, "minutes": round((time.time() - began) / 60),
                 **usage(run), **tiers.summary(run)}
        (HERE / "build.json").write_text(json.dumps(entry, indent=1) + "\n", encoding="utf-8")
        tiers.log(f"ended {status} after {entry['minutes']} min: {json.dumps(entry)}")
    finally:
        services.stop()


if __name__ == "__main__":
    main()
