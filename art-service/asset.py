"""Lab: the workflow behind one generate_media call. The call's own fields go in, a game asset comes out.

    venv/bin/python labs/art-service/asset.py <requests.json> <run dir> [content]

A request is the tool call as the product has it, {id, kind, subject, style, details}, plus the game it belongs to.
Route: Flash-Next reads the call and says which camera it asks for (overhead, three-quarter, side, front) or that it
names none, what sort of thing it is (being, object, flat, effect, surface) and whether it fills its frame; a call that names none takes the camera most of its game's other calls named, then the one its style
names, then front.
Sprite or actor: Flash-Next rewrites the request into a prompt that states that camera by what it sees; MOSS-Image
turbo draws four candidates in one batch and BiRefNet cuts them out; each is checked by arithmetic (whole, one piece)
and then, one at a time until one passes, by Flash-Next (right thing, right camera; with "content", also the props and
state the request named); that one is cropped to its subject. When none pass, one more batch is drawn with the camera
worded steeper.
Tile: Flash-Next names the material; MOSS draws it once; it is made to wrap, its broad tone flattened and its contrast
capped, with the grain faded at the border so it also survives being mirrored. Laid ground is mirrored instead.
Scene: Flash-Next restates the request; MOSS paints it once, full frame; Flash-Next says whether it is the place.
Cell: a tile that is a thing and not a surface (a crate, a door), or a sprite the call says fills its frame, is painted
once edge to edge and not cut out. Effect: light or vapour is painted on black and its brightness becomes its
transparency, since a cut-out has no outline to find.
The LLM and ComfyUI take turns on the one local card, so the steps run in phases across all requests; each step's own
seconds are kept per request in <run dir>/state.json."""
import io, json, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from judge import MODEL, URL, data_url, verdict

HERE = Path(__file__).parent
REPO = HERE.parent.parent
COMFY, LLM = "http://127.0.0.1:8188", "http://localhost:5001"
BATCH, ROUNDS, TILE_SIZE, TILE_CONTRAST = 4, 2, 384, 12.0
VIEWS = ("overhead", "three-quarter", "side", "front")
CANVAS = {"tall": (608, 912), "wide": (912, 608), "square": (768, 768)}
CONTENT = len(sys.argv) > 3 and sys.argv[3] == "content"


def words(name):
    return (HERE / "prompts" / f"{name}.txt").read_text(encoding="utf-8").strip()


def filled(name, **parts):
    text = words(name)
    for key, value in parts.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def ask(text, image=None, most=700):
    content = [{"type": "text", "text": text}] + ([{"type": "image_url", "image_url": {"url": image}}] if image else [])
    body = {"model": MODEL, "messages": [{"role": "user", "content": content}], "max_tokens": most, "temperature": 0,
            "chat_template_kwargs": {"enable_thinking": False}}
    request = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(request, timeout=300))["choices"][0]["message"].get("content") or ""


def draw(kind, prompt, size, seed, batch):
    wf = json.loads((HERE / "workflows" / f"{kind}.json").read_text())
    wf["4"]["inputs"]["text"] = prompt
    wf["6"]["inputs"].update(width=size[0], height=size[1], batch_size=batch)
    wf["7"]["inputs"]["seed"] = seed
    request = urllib.request.Request(COMFY + "/prompt", json.dumps({"prompt": wf}).encode(), {"Content-Type": "application/json"})
    job = json.load(urllib.request.urlopen(request))["prompt_id"]
    while True:
        history = json.load(urllib.request.urlopen(f"{COMFY}/history/{job}"))
        if job in history:
            break
        time.sleep(0.1)
    out = []
    for image in (i for o in history[job]["outputs"].values() for i in o.get("images", [])):
        query = urllib.parse.urlencode({"filename": image["filename"], "subfolder": image["subfolder"], "type": image["type"]})
        out.append(Image.open(io.BytesIO(urllib.request.urlopen(f"{COMFY}/view?{query}").read())).copy())
    return out


def pieces(mask):
    small = np.asarray(Image.fromarray(mask).resize((96, 96), Image.BOX)) > 0
    seen, sizes = np.zeros_like(small), []
    for start in zip(*np.nonzero(small)):
        if seen[start]:
            continue
        stack, count = [start], 0
        seen[start] = True
        while stack:
            y, x = stack.pop()
            count += 1
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < 96 and 0 <= nx < 96 and small[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        sizes.append(count)
    return sorted(sizes, reverse=True)


def measured(image):
    mask = (np.asarray(image.convert("RGBA"))[:, :, 3] > 128).astype(np.uint8) * 255
    solid = mask > 0
    edge = max(solid[:3].mean(), solid[-3:].mean(), solid[:, :3].mean(), solid[:, -3:].mean())
    sizes = pieces(mask) or [0]
    return {"cover": round(float(solid.mean()), 3), "edge": round(float(edge), 3), "main": round(sizes[0] / max(sum(sizes), 1), 3)}


def sound(m):
    return 0.03 <= m["cover"] <= 0.9 and m["edge"] < 0.08 and m["main"] >= 0.8


def shown(image, side=768):
    im = image.convert("RGBA")
    im = im.crop(im.getbbox() or (0, 0, 1, 1))
    page = Image.new("RGBA", (side, side), (128, 128, 128, 255))
    im.thumbnail((side - 90, side - 90))
    page.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    return data_url(page)


def cropped(image, pad=0.06):
    im = image.convert("RGBA")
    box = im.getbbox()
    if not box:
        return im
    grow = int(max(im.size) * pad)
    return im.crop((max(0, box[0] - grow), max(0, box[1] - grow), min(im.width, box[2] + grow), min(im.height, box[3] + grow)))


def wrapped(a, margin):
    for axis in (1, 0):
        a = np.moveaxis(a, axis, 0)
        n = a.shape[0] - margin
        fade = np.linspace(0, 1, margin).reshape((margin,) + (1,) * (a.ndim - 1))
        a = np.concatenate([a[:margin] * fade + a[n:] * (1 - fade), a[margin:n]], 0)
        a = np.moveaxis(a, 0, axis)
    return a


def tile(image, laid, size=TILE_SIZE):
    a = np.asarray(image.convert("RGB"), float)
    if laid:
        half = np.asarray(Image.fromarray(a[:a.shape[0] // 2, :a.shape[1] // 2].astype("uint8")).resize((size // 2, size // 2), Image.LANCZOS), float)
        half = np.concatenate([half, half[:, ::-1]], 1)
        small = np.concatenate([half, half[::-1]], 0)
    else:
        a = wrapped(a, a.shape[0] // 8)
        small = np.asarray(Image.fromarray(a.clip(0, 255).astype("uint8")).resize((size, size), Image.LANCZOS), float)
    mean = small.mean((0, 1))
    thrice = Image.fromarray(np.tile(small, (3, 3, 1)).clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(size / 5))
    detail = small - np.asarray(thrice, float)[size:2 * size, size:2 * size]
    detail *= min(1.0, TILE_CONTRAST / max(float((detail @ [0.2126, 0.7152, 0.0722]).std()), 1e-6))
    if not laid:
        reach = max(size // 32, 2)
        ramp = np.minimum(np.arange(size), np.arange(size)[::-1]).clip(0, reach) / reach
        detail *= np.minimum.outer(ramp, ramp)[:, :, None]
    return Image.fromarray((mean + detail).clip(0, 255).astype("uint8"))


def seam(t):
    a = np.asarray(t, float)
    inner = (np.abs(np.diff(a, axis=0)).mean() + np.abs(np.diff(a, axis=1)).mean()) / 2
    across = max(np.abs(a[0] - a[-1]).mean(), np.abs(a[:, 0] - a[:, -1]).mean(), np.abs(a[0] - a[0, ::-1]).mean(), np.abs(a[:, 0] - a[::-1, 0]).mean())
    return round(float(across / max(inner, 1e-6)), 2)


def field(t, across=4, down=3):
    out = Image.new("RGB", (across * t.width, down * t.height))
    for y in range(down):
        for x in range(across):
            turn = (x * 7 + y * 13) & 3
            each = t.transpose(Image.FLIP_LEFT_RIGHT) if turn & 1 else t
            out.paste(each.transpose(Image.FLIP_TOP_BOTTOM) if turn & 2 else each, (x * t.width, y * t.height))
    return out


def gpu(wanted, held={}):
    if held.get("has") == wanted:
        return
    if held.get("comfy"):
        held.pop("comfy").terminate()
        time.sleep(5)
    if wanted == "comfy":
        urllib.request.urlopen(urllib.request.Request(LLM + "/api/models/unload", b""), timeout=120)
        time.sleep(4)
        held["comfy"] = subprocess.Popen([str(REPO / "labs/rig-lab/safe"), "-m", "30G", str(Path.home() / "Documents/Comfy/comfy-env/bin/python"),
                                          "main.py", "--port", "8188", "--disable-dynamic-vram", "--disable-pinned-memory"],
                                         cwd=Path.home() / "comfy/mess-with-comfy", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(120):
            try:
                urllib.request.urlopen(COMFY + "/system_stats", timeout=2)
                break
            except (urllib.error.URLError, OSError):
                time.sleep(2)
        draw("tile", "warm up", (512, 512), 1, 1)
        draw("sprite", "a grey stone, warm up", (512, 512), 1, 1)
    elif wanted == "llm":
        ask("Say ok.")
    held["has"] = wanted


def timed(entry, step, fn):
    began = time.time()
    out = fn()
    entry["seconds"][step] = round(entry["seconds"].get(step, 0) + time.time() - began, 2)
    return out


def right_camera(view, body, said):
    top, front, facing = said.get("top"), said.get("front"), said.get("facing")
    if body == "flat":
        return True
    if view in ("overhead", "three-quarter"):
        return top == "clear" and front != "full"
    if body != "being":
        return True
    return top != "clear" and facing != ("viewer" if view == "side" else "sideways")


def height(view, candidate):
    said = candidate.get("eyes", {})
    high = {"clear": 2, "sliver": 1}.get(said.get("top"), 0) + {"none": 2, "shortened": 1}.get(said.get("front"), 0)
    return high if view in ("overhead", "three-quarter") else -high


def looked(entry, image):
    said = verdict(ask(filled("eyes", subject=entry["subject"]), shown(image)))
    said["ok"] = said.get("match") is True and right_camera(entry["view"], entry["route"]["body"], said)
    if said["ok"] and CONTENT:
        said["content"] = verdict(ask(filled("eyes-content", subject=entry["subject"]), shown(image)))
        said["ok"] = said["content"].get("match") is True
    return said


def routed(entry):
    said = verdict(ask(filled("route", kind=entry["kind"], subject=entry["subject"], style=entry["style"], details=json.dumps(entry.get("details") or {}, ensure_ascii=False))))
    return {key: said.get(key) if said.get(key) in allowed else allowed[-1]
            for key, allowed in (("view", VIEWS + ("unstated",)), ("style_view", VIEWS + ("unstated",)), ("shape", ("tall", "wide", "square")),
                                 ("body", ("being", "flat", "effect", "surface", "object")), ("frame", ("full", "cutout")))}


def way(entry):
    body, frame = entry["route"]["body"], entry["route"]["frame"]
    if entry["kind"] == "scene":
        return "scene"
    if entry["kind"] == "tile":
        return "tile" if body == "surface" else "cell"
    if frame == "full":
        return "cell"
    return "effect" if body == "effect" else "sprite"


def lit(image):
    a = np.asarray(image.convert("RGB"), float)
    glow = a.max(2)
    alpha = (glow * 1.15).clip(0, 255)
    colour = (a * 255 / np.maximum(glow, 1)[:, :, None]).clip(0, 255)
    out = Image.fromarray(np.dstack([colour, alpha]).astype("uint8"), "RGBA")
    box = Image.fromarray((alpha > 10).astype("uint8") * 255).getbbox()
    return out.crop(box) if box else out


def game_views(entries):
    out = {}
    for game in {e["game"] for e in entries}:
        mine = [e for e in entries if e["game"] == game]
        named = Counter(e["route"]["view"] for e in mine if e["kind"] in ("sprite", "actor") and e["route"]["view"] != "unstated")
        styled = Counter(e["route"]["style_view"] for e in mine if e["route"]["style_view"] != "unstated")
        out[game] = (named or styled or Counter({"front": 1})).most_common(1)[0][0]
    return out


if __name__ == "__main__":
    requests, run = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), Path(sys.argv[2])
    (run / "candidates").mkdir(parents=True, exist_ok=True)
    (run / "assets").mkdir(exist_ok=True)
    state = {r["id"]: {"game": "one", **r, "seconds": {}, "rounds": []} for r in requests if r["kind"] in ("sprite", "actor", "tile", "scene")}
    camera = dict(line.split(" => ") for line in words("camera-words").splitlines())

    def save():
        (run / "state.json").write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")

    gpu("llm")
    for e in state.values():
        e["route"] = timed(e, "route", lambda: routed(e))
    whole = game_views(list(state.values()))
    for e in state.values():
        e["view"] = e["route"]["view"] if e["route"]["view"] != "unstated" else whole[e["game"]]
        e["way"] = way(e)
        body, view = (e.get("details") or {}).get("body") or "not given", (e.get("details") or {}).get("view") or "not said"
        if e["way"] == "tile":
            named = timed(e, "rewrite", lambda: verdict(ask(filled("tile-material", subject=e["subject"]))))
            e["material"], e["laid"] = str(named.get("material", e["subject"])), named.get("laid") is True
            e["prompt"] = filled("tile-draw-" + ("side" if e["view"] in ("side", "front") else "overhead"), material=e["material"])
        elif e["way"] == "scene":
            e["prompt"] = timed(e, "rewrite", lambda: ask(filled("rewrite-scene", subject=e["subject"], view=view, style=e["style"])).strip())
        elif e["way"] in ("cell", "effect"):
            e["prompt"] = timed(e, "rewrite", lambda: ask(filled("rewrite-" + e["way"], subject=e["subject"], camera=camera[e["view"]], style=e["style"])).strip())
        else:
            e["prompt"] = timed(e, "rewrite", lambda: ask(filled("rewrite-" + e["view"], subject=e["subject"], body=body, style=e["style"])).strip())
    save()
    sprites = [e for e in state.values() if e["way"] == "sprite"]
    single = [e for e in state.values() if e["way"] != "sprite"]
    for turn in range(ROUNDS):
        todo = [e for e in sprites if "asset" not in e]
        if not todo:
            break
        gpu("comfy")
        for e in todo:
            if turn:
                for line in words("steeper-" + e["view"]).splitlines():
                    e["prompt"] = e["prompt"].replace(*line.split(" => "))
            images = timed(e, "draw", lambda: draw("sprite", e["prompt"], CANVAS[e["route"]["shape"]], 46 + turn, BATCH))
            paths = []
            for n, image in enumerate(images):
                paths.append(run / "candidates" / f"{e['id']}.{turn}.{n}.png")
                image.save(paths[-1])
            e["rounds"].append([{"path": str(p)} for p in paths])
        if turn == 0:
            for e in single:
                size = (1024, 1024) if e["way"] == "scene" else (768, 768)
                image = timed(e, "draw", lambda: draw("tile", e["prompt"], size, 46, 1)[0])
                image.save(run / "candidates" / f"{e['id']}.png")
                if e["way"] == "tile":
                    image = timed(e, "finish", lambda: tile(image, e["laid"]))
                    e["seam"] = seam(image)
                elif e["way"] == "effect":
                    image = timed(e, "finish", lambda: lit(image))
                elif e["kind"] == "tile":
                    image = image.resize((TILE_SIZE, TILE_SIZE), Image.LANCZOS)
                (image if e["way"] == "effect" else image.convert("RGB")).save(run / "assets" / f"{e['id']}.webp", quality=90)
                e["asset"] = str(run / "assets" / f"{e['id']}.webp")
        save()
        gpu("llm")
        for e in todo:
            cands = e["rounds"][-1]
            images = [Image.open(c["path"]) for c in cands]
            for c, image in zip(cands, images):
                c["measured"] = timed(e, "measure", lambda: measured(image))
            fit = [n for n, c in enumerate(cands) if sound(c["measured"])]
            passed = []
            for n in fit:
                cands[n]["eyes"] = timed(e, "eyes", lambda: looked(e, images[n]))
                if cands[n]["eyes"]["ok"]:
                    passed.append(n)
                    break
            if passed or turn == ROUNDS - 1:
                every = [c for r in e["rounds"] for c in r]
                order = sorted(range(len(every)), key=lambda i: (not every[i].get("eyes", {}).get("ok", False),
                                                                 not every[i].get("eyes", {}).get("match", False),
                                                                 not sound(every[i]["measured"]), -height(e["view"], every[i]), i))
                chosen = every[order[0]]
                e["passed"] = bool(chosen.get("eyes", {}).get("ok")) and sound(chosen["measured"])
                e["chosen"] = chosen["path"]
                timed(e, "finish", lambda: cropped(Image.open(chosen["path"])).save(run / "assets" / f"{e['id']}.webp", quality=90))
                e["asset"] = str(run / "assets" / f"{e['id']}.webp")
            print(e["id"], e["view"], "round", turn, "sound", len(fit), "passed", len(passed), flush=True)
        save()
    gpu("llm")
    for e in single:
        seen = data_url(Image.open(run / "candidates" / f"{e['id']}.png").convert("RGB").resize((640, 640), Image.LANCZOS))
        if e["way"] == "tile":
            e["eyes"] = timed(e, "eyes", lambda: verdict(ask(filled("eyes-tile", material=e["material"]), seen)))
            e["passed"] = e["eyes"].get("match") is True and e["eyes"].get("flat") is True
        else:
            e["eyes"] = timed(e, "eyes", lambda: verdict(ask(filled("eyes-full", subject=e["subject"]), seen)))
            e["passed"] = e["eyes"].get("match") is True and (e["way"] == "effect" or e["eyes"].get("full") is True)
    for e in state.values():
        e["seconds"]["all"] = round(sum(e["seconds"].values()), 2)
    save()
    for name in ("sprite", "tile", "scene", "cell", "effect"):
        group = [e for e in state.values() if e["way"] == name]
        if group:
            took = sorted(e["seconds"]["all"] for e in group)
            print(name, len(group), "| passed", sum(bool(e.get("passed")) for e in group), "| seconds mean", round(sum(took) / len(took), 1),
                  "median", took[len(took) // 2], "max", took[-1], "| over 10 s", sum(t > 10 for t in took), "over 20 s", sum(t > 20 for t in took), flush=True)
    print("views", dict(Counter(e["view"] for e in sprites)), "| stated", sum(e["route"]["view"] != "unstated" for e in sprites), "of", len(sprites), flush=True)
