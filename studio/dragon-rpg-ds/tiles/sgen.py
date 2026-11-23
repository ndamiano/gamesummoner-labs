"""Lab: render sprites through local ComfyUI with the product subject graph and extra framing."""
import json, sys, time, io, os, urllib.request, urllib.parse
from PIL import Image
WF = json.load(open('/home/nick/Documents/ai-agent-test/src/config/workflows/txt2img_subject.json'))
NEG = "worst quality, low quality, blurry, watermark, signature, text, photo, photorealistic, cropped, cut off, out of frame, partial, close-up, clipped edges"
BASE = "http://127.0.0.1:8188"
MAN = {e['id']: e for e in json.load(open(os.path.expanduser('~/output/runs/5a784dae71e9/game/assets.json')))['images']}
BIPED = " Full body from head to feet, compact chibi proportions with a big head and a short stocky body, standing upright, the whole figure inside the frame with empty margin on every side."
WHOLE = " The whole object from top to base inside the frame with empty margin on every side, standing on nothing."

def render(positive, seed, w=1024, h=1024):
    wf = json.loads(json.dumps(WF))
    wf["p"]["inputs"]["text"] = positive; wf["n"]["inputs"]["text"] = NEG
    wf["k"]["inputs"]["seed"] = seed; wf["l"]["inputs"]["width"] = w; wf["l"]["inputs"]["height"] = h
    r = urllib.request.Request(BASE + "/prompt", json.dumps({"prompt": wf}).encode(), {"Content-Type": "application/json"})
    pid = json.load(urllib.request.urlopen(r))["prompt_id"]
    while True:
        hist = json.load(urllib.request.urlopen(f"{BASE}/history/{pid}"))
        if pid in hist: break
        time.sleep(1)
    im = next(i for o in hist[pid]["outputs"].values() for i in o.get("images", []))
    q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im["subfolder"], "type": im["type"]})
    out = Image.open(io.BytesIO(urllib.request.urlopen(f"{BASE}/view?{q}").read())).convert("RGBA")
    return out.crop(out.getbbox())

if __name__ == "__main__":
    jobs = json.load(open(sys.argv[1]))
    for name, j in jobs.items():
        p = j.get("prompt") or MAN[j.get("id", name)]["prompt"]
        if j.get("swap"): p = p.replace(*j["swap"])
        p = p.rstrip(". ") + "." + {"biped": BIPED, "whole": WHOLE, None: ""}[j.get("frame")] + j.get("add", "")
        for s in j.get("seeds", (41, 42)):
            render(p, s, j.get("w", 1024), j.get("h", 1024)).save(f"spr/{name}.{s}.png")
        print(name, "|", p[-260:], flush=True)
