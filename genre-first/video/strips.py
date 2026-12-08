"""Render the caption strips and the mockup frame for the genre-first video."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, STRIP = 960, 640, 46
BG, INK, ACCENT = (10, 12, 20), (238, 230, 214), (232, 112, 58)
SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
out = Path(sys.argv[1])
font = ImageFont.truetype(SERIF, 25)
CAPTIONS = {"generic": ("Step 1", "build the generic game, no theme"),
            "mockup": ("Step 2", "show the builder a picture of the finished game"),
            "final": ("Result", "the same game, redrawn from the picture")}
for name, (head, text) in CAPTIONS.items():
    img = Image.new("RGBA", (W, STRIP), BG + (255,))
    d = ImageDraw.Draw(img)
    d.line([(0, 0), (W, 0)], fill=(60, 62, 74, 255))
    hw, tw = d.textlength(head + "  ·  ", font=font), d.textlength(text, font=font)
    x = (W - hw - tw) / 2
    d.text((x, STRIP / 2), head + "  ·  ", font=font, fill=ACCENT, anchor="lm")
    d.text((x + hw, STRIP / 2), text, font=font, fill=INK, anchor="lm")
    img.save(out / f"strip_{name}.png")
frame = Image.new("RGB", (W, H), BG)
mock = Image.open(sys.argv[2]).convert("RGB").resize((W, 540), Image.LANCZOS)
frame.paste(mock, (0, (H - STRIP - 540) // 2))
frame.save(out / "mockup_frame.png")
