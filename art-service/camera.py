"""Lab: ask Flash-Next where the camera is in each known picture, and set the answers beside Nick's good or not good."""
import json, sys
from pathlib import Path
from judge import ask, framed, verdict

HERE = Path(__file__).parent
QUESTION = (HERE / "prompts/camera.txt").read_text(encoding="utf-8")

if __name__ == "__main__":
    labels = json.loads((HERE / "out/labels.json").read_text(encoding="utf-8"))
    with open(sys.argv[1], "w", encoding="utf-8") as out:
        for job in json.loads((HERE / "out/known.json").read_text(encoding="utf-8")):
            row = {"name": job["name"], "nick": labels.get(job["name"]), **verdict(ask(QUESTION, framed(job["path"])))}
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            print(json.dumps(row, ensure_ascii=False), flush=True)
