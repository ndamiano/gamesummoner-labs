"""Lab: three ways MOSS-Image turbo might give a game-camera sprite, on the six trial assets (ComfyUI mess-with-comfy on :8188).

    venv/bin/python labs/art-service/moss.py

draw: the creative's prompt, text to image. recamera: the run 1 drawing edited to a raised camera. restyle: the 30 degree mesh render redrawn in the drawing's style."""
import io, json, time, urllib.parse, urllib.request, uuid
from pathlib import Path
from PIL import Image

HERE = Path(__file__).parent
FLOWS = Path.home() / "comfy/mess-with-comfy/user/default/workflows"
COMFY = "http://127.0.0.1:8188"
OUT = HERE / "out/moss"
NAMES = ["hero-actor-2.42", "keeper.41", "ashwolf.41", "anvil.41", "chest.41", "tree-ash.41"]
STATE = json.loads((HERE / "out/run1/state.json").read_text(encoding="utf-8"))


def words(name):
    return (HERE / "prompts" / f"{name}.txt").read_text(encoding="utf-8").strip()


def upload(im):
    name = f"artservice-{uuid.uuid4().hex}.png"
    held = io.BytesIO()
    page = Image.new("RGBA", im.size, (128, 128, 128, 255))
    page.alpha_composite(im.convert("RGBA"))
    page.convert("RGB").save(held, "PNG")
    edge = uuid.uuid4().hex
    body = (f"--{edge}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: image/png\r\n\r\n").encode() \
        + held.getvalue() + f"\r\n--{edge}--\r\n".encode()
    request = urllib.request.Request(COMFY + "/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={edge}"})
    return json.load(urllib.request.urlopen(request))["name"]


def run(wf):
    wf["m"] = {"class_type": "BiRefNetRMBG", "inputs": {"model": "BiRefNet-general", "mask_blur": 0, "mask_offset": -1, "invert_output": False,
                                                       "refine_foreground": False, "background": "Alpha", "background_color": "#ffffff", "image": ["8", 0]}}
    wf["9"]["inputs"]["images"] = ["m", 0]
    began = time.time()
    request = urllib.request.Request(COMFY + "/prompt", json.dumps({"prompt": wf}).encode(), {"Content-Type": "application/json"})
    job = json.load(urllib.request.urlopen(request))["prompt_id"]
    while True:
        history = json.load(urllib.request.urlopen(f"{COMFY}/history/{job}"))
        if job in history:
            break
        time.sleep(0.5)
    image = next(i for o in history[job]["outputs"].values() for i in o.get("images", []))
    query = urllib.parse.urlencode({"filename": image["filename"], "subfolder": image["subfolder"], "type": image["type"]})
    return Image.open(io.BytesIO(urllib.request.urlopen(f"{COMFY}/view?{query}").read())), round(time.time() - began, 1)


def draw(name):
    wf = json.loads((FLOWS / "moss-turbo-t2i.json").read_text())
    entry = STATE[name.split(".")[0]]
    wf["4"]["inputs"]["text"] = entry["tries"][0]["prompt"] + " Plain flat grey background."
    wf["6"]["inputs"]["width"], wf["6"]["inputs"]["height"] = 1024, 1024
    wf["7"]["inputs"]["seed"] = 41
    return run(wf)


def edit(prompt, images):
    wf = json.loads((FLOWS / "moss-turbo-edit.json").read_text())
    wf["12"]["inputs"]["image"] = upload(images[0])
    for n, im in enumerate(images[1:], 1):
        wf[f"l{n}"] = {"class_type": "LoadImage", "inputs": {"image": upload(im)}}
        wf[f"s{n}"] = {"class_type": "ImageScaleToTotalPixels", "inputs": {"image": [f"l{n}", 0], "upscale_method": "lanczos", "megapixels": 1.0, "resolution_steps": 16}}
        wf["4"]["inputs"][f"images.image_{n}"] = wf["5"]["inputs"][f"images.image_{n}"] = [f"s{n}", 0]
    wf["4"]["inputs"]["prompt"] = prompt
    wf["7"]["inputs"]["seed"] = 41
    return run(wf)


def squared(im):
    im = im.convert("RGBA")
    im = im.crop(im.getbbox())
    side = round(max(im.size) * 1.2)
    page = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    page.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    return page.resize((1024, 1024), Image.LANCZOS)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        drawn = squared(Image.open(HERE / "out/run1/renders" / f"{name}.png"))
        mesh = squared(Image.open(HERE / "out/view" / f"{name}.30.png"))
        for arm, make in (("draw", lambda: draw(name)), ("recamera", lambda: edit(words("moss-recamera"), [drawn])),
                          ("restyle", lambda: edit(words("moss-restyle"), [mesh, drawn]))):
            image, seconds = make()
            image.save(OUT / f"{name}.{arm}.png")
            print(name, arm, seconds, "s", flush=True)
