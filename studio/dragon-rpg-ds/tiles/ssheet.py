import sys, glob
from PIL import Image, ImageDraw
fs = sorted(glob.glob(sys.argv[1])); cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6; c = 230
sh = Image.new("RGB", (cols * c, ((len(fs) + cols - 1) // cols) * c), (120, 90, 60)); d = ImageDraw.Draw(sh)
for i, f in enumerate(fs):
    im = Image.open(f).convert("RGBA"); t = im.copy(); t.thumbnail((c - 10, c - 24)); x = (i % cols) * c; y = (i // cols) * c
    sh.paste(t, (x + 5, y + 18), t); d.text((x + 4, y + 2), f.split("/")[-1][:-4] + f" {im.width}x{im.height}", fill="white")
sh.save(sys.argv[2])
