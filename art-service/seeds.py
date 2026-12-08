"""Lab: one prompt file through MOSS-Image turbo text to image at several seeds, as a sheet (ComfyUI mess-with-comfy on :8188).

    venv/bin/python labs/art-service/seeds.py <prompt name> <how many>"""
import json, sys
from PIL import Image, ImageDraw
from moss import FLOWS, HERE, run, words

if __name__ == "__main__":
    name, count = sys.argv[1], int(sys.argv[2])
    out = HERE / "out/seeds"
    out.mkdir(parents=True, exist_ok=True)
    cell, cols = 400, 5
    sheet = Image.new("RGB", (cols * cell, -(-count // cols) * cell), (128, 128, 128))
    for n in range(count):
        wf = json.loads((FLOWS / "moss-turbo-t2i.json").read_text())
        wf["4"]["inputs"]["text"] = words(name)
        wf["6"]["inputs"]["width"], wf["6"]["inputs"]["height"] = 1024, 1024
        wf["7"]["inputs"]["seed"] = 41 + n
        image, seconds = run(wf)
        image.save(out / f"{name}.{41 + n}.png")
        image = image.crop(image.getbbox())
        image.thumbnail((cell - 16, cell - 16))
        sheet.paste(image, ((n % cols) * cell + (cell - image.width) // 2, (n // cols) * cell + (cell - image.height) // 2), image)
        ImageDraw.Draw(sheet).text(((n % cols) * cell + 6, (n // cols) * cell + 4), f"seed {41 + n}", fill="white")
        print(41 + n, seconds, "s", flush=True)
    sheet.save(HERE / f"out/shots/seeds-{name}.png")
