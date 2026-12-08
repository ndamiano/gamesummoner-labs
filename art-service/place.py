"""Lab: ask the product's image edit model to draw a thing standing on a picture of the game's own ground, so the ground and the thing are painted together.

    venv/bin/python labs/art-service/place.py <ground picture> <subject> <style> <out png> [seed]

Wants ComfyUI on 8188 with the card to itself. The wording in prompts/place.txt is a draft."""
import io, json, sys, time, urllib.parse, urllib.request, uuid
from pathlib import Path
from PIL import Image

HERE = Path(__file__).parent
REPO = HERE.parent.parent
COMFY = "http://127.0.0.1:8188"


def sent(image):
    held = io.BytesIO()
    image.save(held, "PNG")
    edge, name = uuid.uuid4().hex, f"place-{uuid.uuid4().hex[:8]}.png"
    body = (f"--{edge}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: image/png\r\n\r\n").encode() + held.getvalue() + f"\r\n--{edge}--\r\n".encode()
    request = urllib.request.Request(COMFY + "/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={edge}"})
    return json.load(urllib.request.urlopen(request))["name"]


def fetched(job):
    while True:
        history = json.load(urllib.request.urlopen(f"{COMFY}/history/{job}"))
        if job in history:
            break
        time.sleep(0.5)
    image = next(i for o in history[job]["outputs"].values() for i in o.get("images", []))
    query = urllib.parse.urlencode({"filename": image["filename"], "subfolder": image["subfolder"], "type": image["type"]})
    return Image.open(io.BytesIO(urllib.request.urlopen(f"{COMFY}/view?{query}").read())).copy()


def placed(ground, subject, style, seed):
    wf = json.loads((REPO / "src/config/workflows/imgedit_scene.json").read_text())
    wf["li"]["inputs"]["image"] = sent(ground)
    wf["p"]["inputs"]["prompt"] = (HERE / "prompts/place.txt").read_text(encoding="utf-8").strip().replace("{subject}", subject).replace("{style}", style)
    wf["k"]["inputs"]["seed"] = seed
    request = urllib.request.Request(COMFY + "/prompt", json.dumps({"prompt": wf}).encode(), {"Content-Type": "application/json"})
    return fetched(json.load(urllib.request.urlopen(request))["prompt_id"])


if __name__ == "__main__":
    began = time.time()
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    placed(Image.open(sys.argv[1]).convert("RGB"), sys.argv[2], sys.argv[3], seed).save(sys.argv[4])
    print(round(time.time() - began, 1), "s", flush=True)
