"""Lab: draw every image a game asked for, look at each one beside its request, draw again on disagreement, and install the accepted art in a copy of the game.

    venv/bin/python labs/art-service/loop.py <game dir> <run dir>

Each round renders on ComfyUI, then judges on Flash-Next; the two take turns on the card. The first redraw is a new seed, the second a prompt rewritten from what the judge saw. State is kept in <run dir>/state.json and a rerun picks up where it stopped."""
import io, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image
from judge import ask, data_url, framed, verdict, QUESTION

HERE = Path(__file__).parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "labs/studio/dragon-rpg-ds/tiles"))
from mk import field, packed, tile32

COMFY, LLM = "http://127.0.0.1:8188", "http://localhost:5001"
SEEDS = (41, 42, 43)
ORIGINALS = [Path.home() / "output/studio/dragon-rpg-ds-sprites-orig", Path.home() / "output/studio/dragon-rpg-ds-tiles-orig"]


def words(name):
    return (HERE / "prompts" / f"{name}.txt").read_text(encoding="utf-8").strip()


def drawn_sizes(game):
    source = (game / "src/render/art.js").read_text(encoding="utf-8")
    found = re.findall(r"path: '([^']+)', w: (\d+), h: (\d+)([^}]*)\}", source)
    return {path: (int(w), int(h), "feet" in rest) for path, w, h, rest in found}


def canvas(w, h):
    ratio = min(max(w / h, 0.4), 2.5)
    if 0.8 <= ratio <= 1.25:
        return 1024, 1024
    return round(1024 * ratio ** 0.5 / 32) * 32, round(1024 / ratio ** 0.5 / 32) * 32


def frame(image):
    if image["kind"] != "actor":
        return words("frame-object")
    return words("frame-biped") if (image.get("details") or {}).get("body") == "biped" else words("frame-creature")


def first_state(game):
    sizes = drawn_sizes(game)
    state = {}
    for image in json.loads((game / "assets.json").read_text(encoding="utf-8"))["images"]:
        w, h, _ = sizes.get(image["file"], (1, 1, False))
        entry = {"kind": image["kind"], "file": image["file"], "subject": image["subject"], "tries": [], "accepted": None}
        if image["kind"] == "tile":
            entry["material"] = ask(words("tile-material").replace("{subject}", image["subject"])).strip().rstrip(".")
            entry["base"], entry["size"] = entry["material"], [1024, 1024]
        else:
            entry["base"], entry["frame"], entry["size"] = image["prompt"], frame(image), list(canvas(w, h))
        state[image["id"]] = entry
        print("request", image["id"], entry["size"], entry.get("material", ""), flush=True)
    return state


def positive(entry):
    if entry["kind"] == "tile":
        return words("tile").replace("{material}", entry["base"])
    return entry["base"].rstrip(". ") + ". " + entry["frame"]


def graph(entry, seed):
    if entry["kind"] == "tile":
        wf = json.loads((REPO / "src/config/workflows/txt2img_tile.json").read_text())
        wf["6"]["inputs"]["text"], wf["7"]["inputs"]["text"] = positive(entry), words("negative-tile")
        wf["3"]["inputs"]["seed"] = seed
        wf["5"]["inputs"]["width"], wf["5"]["inputs"]["height"] = entry["size"]
        wf["9"]["inputs"]["images"] = ["8", 0]
        wf.pop("47", None)
        return wf
    wf = json.loads((REPO / "src/config/workflows/txt2img_subject.json").read_text())
    wf["p"]["inputs"]["text"], wf["n"]["inputs"]["text"] = positive(entry), words("negative-subject")
    wf["k"]["inputs"]["seed"] = seed
    wf["l"]["inputs"]["width"], wf["l"]["inputs"]["height"] = entry["size"]
    return wf


def render(entry, seed):
    request = urllib.request.Request(COMFY + "/prompt", json.dumps({"prompt": graph(entry, seed)}).encode(),
                                     {"Content-Type": "application/json"})
    job = json.load(urllib.request.urlopen(request))["prompt_id"]
    while True:
        history = json.load(urllib.request.urlopen(f"{COMFY}/history/{job}"))
        if job in history:
            break
        time.sleep(1)
    image = next(i for o in history[job]["outputs"].values() for i in o.get("images", []))
    query = urllib.parse.urlencode({"filename": image["filename"], "subfolder": image["subfolder"], "type": image["type"]})
    return Image.open(io.BytesIO(urllib.request.urlopen(f"{COMFY}/view?{query}").read()))


def comfy_up():
    urllib.request.urlopen(urllib.request.Request(LLM + "/api/models/unload", b""), timeout=120)
    time.sleep(5)
    comfy = subprocess.Popen([str(REPO / "labs/rig-lab/safe"), "-m", "30G", str(Path.home() / "Documents/Comfy/comfy-env/bin/python"),
                              "main.py", "--port", "8188", "--disable-dynamic-vram", "--disable-pinned-memory"],
                             cwd=Path.home() / "comfy/mess-with-comfy", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(180):
        try:
            urllib.request.urlopen(COMFY + "/system_stats", timeout=2)
            return comfy
        except (urllib.error.URLError, OSError):
            time.sleep(2)
    comfy.terminate()
    raise SystemExit("ComfyUI did not come up")


def comfy_down(comfy):
    comfy.terminate()
    comfy.wait(timeout=120)
    time.sleep(5)


def tile_of(path):
    return tile32(str(path), 256, "soft", hp=5)


def look(entry, path):
    if entry["kind"] == "tile":
        return verdict(ask(words("judge-tile").replace("{material}", entry["material"]), data_url(field(tile_of(path), 12, 8, 2))))
    return verdict(ask(QUESTION.replace("{subject}", entry["subject"]), framed(path)))


def rewritten(entry):
    first, second = (t["verdict"] for t in entry["tries"][-2:])
    filled = words("redraw")
    for key, value in {"subject": entry["subject"], "prompt": entry["base"], "shows1": first.get("shows", ""),
                       "problem1": first.get("problem", ""), "shows2": second.get("shows", ""),
                       "problem2": second.get("problem", "")}.items():
        filled = filled.replace("{" + key + "}", str(value))
    return ask(filled).strip().strip('"') or entry["base"]


def install(game, run, state):
    copy = run / "game"
    if copy.exists():
        shutil.rmtree(copy)
    shutil.copytree(game, copy)
    for folder in ORIGINALS:
        for original in folder.glob("*.webp"):
            shutil.copy(original, copy / "assets" / original.name)
    sizes = drawn_sizes(game)
    for name, entry in state.items():
        if not entry["accepted"]:
            continue
        if entry["kind"] == "tile":
            packed(tile_of(entry["accepted"])).save(copy / entry["file"], lossless=True)
            continue
        w, h, feet = sizes.get(entry["file"], (1, 1, False))
        im = Image.open(entry["accepted"]).convert("RGBA")
        im = im.crop(im.getbbox())
        W, H = max(im.width, round(im.height * w / h)), max(im.height, round(im.width * h / w))
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        out.paste(im, ((W - im.width) // 2, H - im.height if feet else (H - im.height) // 2))
        out.thumbnail((1024, 1024))
        out.save(copy / entry["file"], lossless=True)


if __name__ == "__main__":
    game, run = Path(sys.argv[1]).expanduser(), Path(sys.argv[2])
    (run / "renders").mkdir(parents=True, exist_ok=True)
    held = run / "state.json"
    state = json.loads(held.read_text(encoding="utf-8")) if held.exists() else first_state(game)

    def save():
        held.write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")

    save()
    for turn, seed in enumerate(SEEDS):
        todo = [n for n, e in state.items() if not e["accepted"] and len(e["tries"]) <= turn]
        todo += [n for n, e in state.items() if not e["accepted"] and len(e["tries"]) == turn + 1 and "verdict" not in e["tries"][-1]]
        if not todo:
            break
        draw = [n for n in todo if len(state[n]["tries"]) <= turn]
        if draw:
            comfy = comfy_up()
            try:
                for name in sorted(draw, key=lambda n: state[n]["kind"]):
                    entry = state[name]
                    path = run / "renders" / f"{name}.{seed}.png"
                    began = time.time()
                    render(entry, seed).save(path)
                    entry["tries"].append({"seed": seed, "prompt": positive(entry), "path": str(path)})
                    save()
                    print("render", name, seed, round(time.time() - began), "s", flush=True)
            finally:
                comfy_down(comfy)
        for name in todo:
            entry = state[name]
            attempt = entry["tries"][-1]
            attempt["verdict"] = look(entry, attempt["path"])
            if attempt["verdict"].get("match") is True and attempt["verdict"].get("whole") is True:
                entry["accepted"] = attempt["path"]
            elif len(entry["tries"]) == 2:
                entry["base"] = rewritten(entry)
            save()
            print("judge", name, seed, json.dumps(attempt["verdict"], ensure_ascii=False), flush=True)
    install(game, run, state)
    done = [e for e in state.values() if e["accepted"]]
    print("accepted", len(done), "of", len(state), "in", sum(len(e["tries"]) for e in state.values()), "renders", flush=True)
