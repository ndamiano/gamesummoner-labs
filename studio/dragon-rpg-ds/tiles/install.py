"""Lab: pad each sprite to the aspect the game draws it at and install it, keeping the originals."""
import re, os, sys, json, shutil
from PIL import Image
G = os.path.expanduser('~/output/runs/5a784dae71e9/game'); B = os.path.expanduser('~/output/studio/dragon-rpg-ds-sprites-orig'); os.makedirs(B, exist_ok=True)
picks = json.load(open(sys.argv[1]))
src = open(G + '/src/render/art.js').read()
seen = set()
for k, p, w, h, rest in re.findall(r"'?([\w-]+)'?:\s*\{ path: '([^']+)', w: (\d+), h: (\d+)([^}]*)\}", src):
    if 'tile' in rest or p in seen: continue
    seen.add(p); w, h = int(w), int(h); name = os.path.basename(p)
    if not os.path.exists(f"{B}/{name}"): shutil.copy(f"{G}/{p}", f"{B}/{name}")
    im = Image.open(picks.get(name[:-5]) or f"{B}/{name}").convert("RGBA"); im = im.crop(im.getbbox())
    W = max(im.width, round(im.height * w / h)); H = max(im.height, round(im.width * h / w))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(im, ((W - im.width) // 2, H - im.height if 'feet' in rest else (H - im.height) // 2))
    out.thumbnail((1024, 1024)); out.save(f"{G}/{p}", lossless=True)
    print(name, im.size, '->', out.size, 'new' if name[:-5] in picks else '')
