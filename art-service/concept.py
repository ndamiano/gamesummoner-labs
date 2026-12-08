"""Lab: ask the product's image edit model to repaint a game screenshot as concept art of the same place with the same layout.

    venv/bin/python labs/art-service/concept.py <screenshot> <place> <style> <out png> [seed]

Wants ComfyUI on 8188 with the card to itself. The wording in prompts/concept.txt is a draft."""
import json, sys, time, urllib.request
from pathlib import Path
from PIL import Image
from place import COMFY, HERE, REPO, fetched, sent


def repainted(shot, place, style, seed):
    wf = json.loads((REPO / "src/config/workflows/imgedit_scene.json").read_text())
    wf["li"]["inputs"]["image"] = sent(shot)
    wf["p"]["inputs"]["prompt"] = (HERE / "prompts/concept.txt").read_text(encoding="utf-8").strip().replace("{place}", place).replace("{style}", style)
    wf["k"]["inputs"]["seed"] = seed
    request = urllib.request.Request(COMFY + "/prompt", json.dumps({"prompt": wf}).encode(), {"Content-Type": "application/json"})
    return fetched(json.load(urllib.request.urlopen(request))["prompt_id"])


if __name__ == "__main__":
    began = time.time()
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    repainted(Image.open(sys.argv[1]).convert("RGB"), sys.argv[2], sys.argv[3], seed).save(sys.argv[4])
    print(round(time.time() - began, 1), "s", flush=True)
