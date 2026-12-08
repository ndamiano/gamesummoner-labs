"""Lab: copy a base game and put a run's finished assets into it the way this one game draws them.

    venv/bin/python labs/art-service/install_assets.py <base game> <run dir>

The workflow hands back what the product does: a sprite cropped to its subject, a 384 px tile. This game stretches a sprite
to a fixed box and samples the middle third of a tile, so the sprite is padded to its box's shape and the tile is laid 3 by 3."""
import json, shutil, sys
from pathlib import Path
from PIL import Image
from loop import drawn_sizes

if __name__ == "__main__":
    base, run = Path(sys.argv[1]), Path(sys.argv[2])
    if (run / "game").exists():
        shutil.rmtree(run / "game")
    shutil.copytree(base, run / "game")
    sizes = drawn_sizes(base)
    for e in json.loads((run / "state.json").read_text(encoding="utf-8")).values():
        im = Image.open(e["asset"])
        if e["kind"] == "tile":
            small = im.convert("RGB").resize((128, 128), Image.LANCZOS)
            im = Image.new("RGB", (384, 384))
            for x in range(3):
                for y in range(3):
                    im.paste(small, (x * 128, y * 128))
        else:
            w, h, feet = sizes[e["file"]]
            im = im.convert("RGBA")
            im = im.crop(im.getbbox())
            W, H = max(im.width, round(im.height * w / h)), max(im.height, round(im.width * h / w))
            padded = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            padded.paste(im, ((W - im.width) // 2, H - im.height if feet else (H - im.height) // 2))
            im = padded
        im.save(run / "game" / e["file"], lossless=True)
