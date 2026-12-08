"""Lab: list every asset the battery runs delivered as jobs for the phone voting page, shuffled so any first stretch is a fair sample.

    venv/bin/python labs/art-service/battery_jobs.py <out jobs.json> <run dir>..."""
import json, random, sys
from pathlib import Path

HERE = Path(__file__).parent
SHOW = {"sprite": "cutout", "cell": "cutout", "effect": "dark", "tile": "tile", "scene": "full"}

if __name__ == "__main__":
    jobs = []
    for run in sys.argv[2:]:
        state = json.loads((HERE / run / "state.json").read_text(encoding="utf-8"))
        for name, entry in state.items():
            if not entry.get("asset"):
                continue
            asked = (entry.get("details") or {}).get("view") or "none"
            jobs.append({"name": f"{Path(run).name}/{name}", "path": str(HERE / entry["asset"]), "subject": entry["subject"],
                         "show": SHOW[entry["way"]],
                         "note": f"kind {entry['kind']} · view asked: {asked} · drawn as {entry['way']}, {entry['view']} · style: {entry['style']}"})
    random.Random(7).shuffle(jobs)
    Path(sys.argv[1]).write_text(json.dumps(jobs, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(jobs), "jobs")
