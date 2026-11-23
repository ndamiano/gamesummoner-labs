"""Lab: turn a render into the 384px file the game samples (centre third -> one 32px tile, randomly flipped)."""
import json, sys, numpy as np
from PIL import Image, ImageFilter

def tile32(path, crop, mode, contrast=1.0, hp=0, off=(0.5, 0.5), xy=None, gain=1.0):
    im = Image.open(path).convert("RGB"); W = im.width
    x = int((W - crop) * off[0]); y = int((W - crop) * off[1])
    if xy: x, y = xy
    n = 16 if mode == "kal" else 32
    a = np.asarray(im.crop((x, y, x + crop, y + crop)).resize((n, n), Image.LANCZOS), float)
    if mode == "kal":
        a = np.concatenate([a, a[:, ::-1]], 1); a = np.concatenate([a, a[::-1]], 0)
    mean = a.mean((0, 1))
    if hp:
        big = np.asarray(Image.fromarray(np.tile(a, (3, 3, 1)).clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(hp)), float)[32:64, 32:64]
        a = a - big + mean
    a = ((a - mean) * contrast + mean) * gain
    return Image.fromarray(a.clip(0, 255).astype("uint8"))

def packed(t):
    big = t.resize((128, 128), Image.NEAREST); out = Image.new("RGB", (384, 384))
    for i in range(3):
        for j in range(3): out.paste(big, (i * 128, j * 128))
    return out

def field(t, w=24, h=12, scale=2):
    out = Image.new("RGB", (w * 32, h * 32))
    for ty in range(h):
        for tx in range(w):
            v = (tx * 7 + ty * 13) & 3; u = t
            if v & 1: u = u.transpose(Image.FLIP_LEFT_RIGHT)
            if v & 2: u = u.transpose(Image.FLIP_TOP_BOTTOM)
            out.paste(u, (tx * 32, ty * 32))
    return out.resize((w * 32 * scale, h * 32 * scale), Image.NEAREST)

def lum(t):
    a = np.asarray(t, float) / 255; l = a @ [0.2126, 0.7152, 0.0722]; return round(l.mean(), 3), round(l.std(), 3)

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1])); sheet = Image.new("RGB", (4 * 400, ((len(spec) + 3) // 4) * 264), "white")
    for i, (k, s) in enumerate(spec.items()):
        t = tile32(s["src"], s["crop"], s["mode"], s.get("contrast", 1), s.get("hp", 0), tuple(s.get("off", (0.5, 0.5))), s.get("xy"), s.get("gain", 1))
        packed(t).save(f"out/{k}.png"); print(k, lum(t))
        sheet.paste(field(t, 12, 8, 1), ((i % 4) * 400, (i // 4) * 264))
    sheet.save("sheet.png")
