"""Lab: draw concept art of one game room from its list of things and ways out, then have the eyes write down what the picture holds so a game can be built to match it.

    venv/bin/python labs/art-service/room.py <run dir with room.json> draw
    venv/bin/python labs/art-service/room.py <run dir with room.json> read <concept number>

draw wants ComfyUI on 8188 and read wants Flash-Next on 5001, each with the card to itself. The wording in prompts/room-concept.txt and prompts/room-read.txt is a draft."""
import base64, io, json, sys, time
from pathlib import Path
from PIL import Image, ImageDraw
import asset

HERE = Path(__file__).parent


def filled(name, room):
    text = (HERE / "prompts" / f"{name}.txt").read_text(encoding="utf-8").strip()
    for key, value in room.items():
        text = text.replace("{" + key + "}", ", ".join(value) if isinstance(value, list) else value)
    return text


def marked(picture, seen):
    out = picture.convert("RGB")
    pen = ImageDraw.Draw(out, "RGBA")
    w, h = out.size
    pen.polygon([(x * w / 100, y * h / 100) for x, y in seen["floor"]], fill=(80, 200, 255, 50), outline=(80, 200, 255, 255))
    for group, colour in (("things", (255, 255, 0)), ("exits", (0, 255, 120))):
        for thing in seen[group]:
            l, t, r, b = thing["box"]
            tint = colour if thing.get("asked", True) else (255, 90, 90)
            pen.rectangle((l * w / 100, t * h / 100, r * w / 100, b * h / 100), outline=tint + (255,), width=3)
            pen.text((l * w / 100 + 4, t * h / 100 + 4), thing["name"], fill=tint + (255,))
    return out


if __name__ == "__main__":
    run = Path(sys.argv[1])
    room = json.loads((run / "room.json").read_text(encoding="utf-8"))
    if sys.argv[2] == "draw":
        began = time.time()
        for spot, picture in enumerate(asset.draw("tile", filled("room-concept", room), (1216, 736), 46, 4)):
            picture.convert("RGB").save(run / f"concept.{spot}.png")
        print(round(time.time() - began, 1), "s", flush=True)
    else:
        picture = Image.open(run / f"concept.{sys.argv[3]}.png")
        held = io.BytesIO()
        picture.save(held, "PNG")
        began = time.time()
        said = asset.ask(filled("room-read", room), "data:image/png;base64," + base64.b64encode(held.getvalue()).decode(), 3000)
        print(round(time.time() - began, 1), "s", flush=True)
        seen = json.loads(said[said.index("{"):said.rindex("}") + 1])
        (run / f"read.{sys.argv[3]}.json").write_text(json.dumps(seen, indent=1), encoding="utf-8")
        marked(picture, seen).save(run / f"read.{sys.argv[3]}.png")
