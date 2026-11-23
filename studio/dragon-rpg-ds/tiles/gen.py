"""Lab: render tile exemplars through local ComfyUI with the product tile workflow."""
import json, sys, time, io, urllib.request, urllib.parse, re
from PIL import Image
WF = json.load(open('/home/nick/Documents/ai-agent-test/src/config/workflows/txt2img_tile.json'))
BASE = "http://127.0.0.1:8188"

def post(path, body):
    r = urllib.request.Request(BASE + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r))

def render(positive, negative, seed, size=1024):
    wf = json.loads(json.dumps(WF))
    wf["6"]["inputs"]["text"] = positive; wf["7"]["inputs"]["text"] = negative
    wf["3"]["inputs"]["seed"] = seed; wf["5"]["inputs"]["width"] = size; wf["5"]["inputs"]["height"] = size
    pid = post("/prompt", {"prompt": wf})["prompt_id"]
    while True:
        h = json.load(urllib.request.urlopen(f"{BASE}/history/{pid}"))
        if pid in h: break
        time.sleep(0.5)
    im = next(i for o in h[pid]["outputs"].values() for i in o.get("images", []))
    q = urllib.parse.urlencode({"filename": im["filename"], "subfolder": im["subfolder"], "type": im["type"]})
    return Image.open(io.BytesIO(urllib.request.urlopen(f"{BASE}/view?{q}").read())).convert("RGB")

NEG = "blurry, low quality, text, watermark, signature, people, person, animal, border, frame, vignette, cracks, cracked ground"

def material(subject):
    return re.split(r", (?:a flat even texture|muted|evenly lit|no )", subject)[0]

def rewritten(subject):
    return (f"seamless top-down game ground texture, {material(subject)}, uniform fine grain filling the whole frame edge to edge, "
            "flat matte hand-painted, soft and even, muted, low contrast, zoomed out")
NEG2 = NEG + ", leaves, leaf, flowers, plants, pebbles, rocks, objects, outlines, cartoon, shapes, pattern, shadow, highlights, depth, 3d, photo"

if __name__ == "__main__":
    P = json.load(open(sys.argv[1])); out = sys.argv[2]
    for k in sys.argv[3:]:
        e = P[k]
        render(e["prompt"], NEG, 11).save(f"{out}/{k}.orig.png")
        for s in (11, 12):
            render(rewritten(e["subject"]), NEG2, s).save(f"{out}/{k}.new{s}.png")
        print(k, "|", rewritten(e["subject"]), flush=True)
