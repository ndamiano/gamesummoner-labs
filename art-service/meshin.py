"""Lab: copy the run 1 game and install the mesh renders taken at one camera height over the six trial assets.

    venv/bin/python labs/art-service/meshin.py <height degrees>"""
import shutil, sys
from pathlib import Path
from PIL import Image
from loop import drawn_sizes

HERE = Path(__file__).parent
height = sys.argv[1]
source, copy = HERE / "out/run1/game", HERE / f"out/mesh{height}/game"
if copy.exists():
    shutil.rmtree(copy)
shutil.copytree(source, copy)
sizes = drawn_sizes(source)
for render in sorted((HERE / "out/view").glob(f"*.{height}.png")):
    file = "assets/" + render.name.split(".")[0] + ".webp"
    w, h, feet = sizes[file]
    im = Image.open(render).convert("RGBA")
    im = im.crop(im.getbbox())
    W, H = max(im.width, round(im.height * w / h)), max(im.height, round(im.width * h / w))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(im, ((W - im.width) // 2, H - im.height if feet else (H - im.height) // 2))
    out.save(copy / file, lossless=True)
    print(file, im.size, "->", out.size)
