"""Lab: redraw every sprite the game draws with MOSS-Image turbo from a prompt rewritten to state the game's camera, and install them in a copy of the shipped game.

    venv/bin/python labs/art-service/regen.py prompts <run>     (Flash-Next rewrites each request; out/<run>/prompts.json)
    venv/bin/python labs/art-service/regen.py render <run>      (ComfyUI mess-with-comfy on :8188; out/<run>/renders, out/<run>/game)"""
import json, shutil, sys, time
from pathlib import Path
from PIL import Image
from judge import ask
from loop import drawn_sizes

HERE = Path(__file__).parent
RUN = HERE / "out" / sys.argv[2]
BASE = HERE / "out/before/game"
HERO = ("hero-actor-2", HERE / "out/seeds/hero-g.46.png")


def requests():
    drawn = drawn_sizes(BASE)
    images = json.loads((BASE / "assets.json").read_text(encoding="utf-8"))["images"]
    return [i for i in images if i["kind"] != "tile" and i["file"] in drawn]


def size(w, h):
    ratio = min(max(w / h, 0.5), 2.0)
    if 0.8 <= ratio <= 1.25:
        return 1024, 1024
    return round(1024 * ratio ** 0.5 / 16) * 16, round(1024 / ratio ** 0.5 / 16) * 16


def install(picture, file, sizes):
    w, h, feet = sizes[file]
    im = Image.open(picture).convert("RGBA")
    im = im.crop(im.getbbox())
    W, H = max(im.width, round(im.height * w / h)), max(im.height, round(im.width * h / w))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(im, ((W - im.width) // 2, H - im.height if feet else (H - im.height) // 2))
    out.thumbnail((1024, 1024))
    out.save(RUN / "game" / file, lossless=True)


if __name__ == "__main__":
    RUN.mkdir(parents=True, exist_ok=True)
    held = RUN / "prompts.json"
    if sys.argv[1] == "prompts":
        question = (HERE / "prompts/camera-rewrite.txt").read_text(encoding="utf-8")
        prompts = {}
        for image in requests():
            if image["id"] != HERO[0]:
                prompts[image["id"]] = ask(question.replace("{subject}", image["subject"])).strip()
                held.write_text(json.dumps(prompts, indent=1, ensure_ascii=False), encoding="utf-8")
                print(image["id"], "|", prompts[image["id"]][:160], flush=True)
    else:
        from moss import FLOWS, run
        prompts = json.loads(held.read_text(encoding="utf-8"))
        sizes = drawn_sizes(BASE)
        (RUN / "renders").mkdir(exist_ok=True)
        if (RUN / "game").exists():
            shutil.rmtree(RUN / "game")
        shutil.copytree(BASE, RUN / "game")
        began = time.time()
        for image in requests():
            picture = RUN / "renders" / f"{image['id']}.png"
            if image["id"] == HERO[0]:
                shutil.copy(HERO[1], picture)
            else:
                wf = json.loads((FLOWS / "moss-turbo-t2i.json").read_text())
                wf["4"]["inputs"]["text"] = prompts[image["id"]]
                wf["6"]["inputs"]["width"], wf["6"]["inputs"]["height"] = size(*sizes[image["file"]][:2])
                wf["7"]["inputs"]["seed"] = 46
                made, seconds = run(wf)
                made.save(picture)
                print(image["id"], seconds, "s", flush=True)
            install(picture, image["file"], sizes)
        print("all", round(time.time() - began), "s", flush=True)
