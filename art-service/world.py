"""Lab: go from a game idea to rooms built out of one reusable set of drawn assets, top down: area as a place, its things, its rooms, where things go, then the room laid out on a grid from a concept picture the eyes read back.

    venv/bin/python labs/art-service/world.py <run dir with game.txt, area.txt, style.txt> plan|concept|read|asks|ground|build

plan writes area.json and rooms.json on the language model. concept draws four concept pictures a room on ComfyUI. read has the eyes box each thing and lays every picture on the room's grid, keeping the first a player can cross. asks writes requests.json for asset.py, one ask a thing, to be run into <run dir>/art. ground draws the area's floor, wall top and wall face. build lays ground, things and light into room pictures. Each model step swaps the card through asset.gpu. Every prompts/world-*.txt is a draft."""
import base64, io, json, sys, time
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import asset

HERE = Path(__file__).parent
T = 96
WALL = 2


def filled(name, **said):
    text = (HERE / "prompts" / f"{name}.txt").read_text(encoding="utf-8").strip()
    for key, value in said.items():
        text = text.replace("{" + key + "}", str(value))
    return text


def answered(name, image=None, **said):
    began = time.time()
    got = asset.ask(filled(name, **said), image, 3000)
    print(name, round(time.time() - began, 1), "s", flush=True)
    return json.loads(got[got.index("{"):got.rindex("}") + 1])


def held(run, name):
    return json.loads((run / f"{name}.json").read_text(encoding="utf-8"))


def kept(run, name, value):
    (run / f"{name}.json").write_text(json.dumps(value, indent=1, ensure_ascii=False), encoding="utf-8")


def plan(run):
    given = {name: (run / f"{name}.txt").read_text(encoding="utf-8").strip() for name in ("game", "area", "style")}
    asset.gpu("llm")
    area = answered("world-area", **given)
    kept(run, "area", area)
    listed = "; ".join(f"{t['id']}: {t['name']} ({t['sits']})" for t in area["things"])
    rooms = answered("world-rooms", game=given["game"], area=given["area"], place=area["what"] + " " + area["who"], things=listed)["rooms"]
    known = {t["id"]: t for t in area["things"]}
    for room in rooms:
        ids = [i for i in dict.fromkeys(room["needs"] + room["extras"]) if i in known]
        things = "; ".join(f"{i}: {known[i]['name']} (sits: {known[i]['sits']})" for i in ids)
        placed = answered("world-place", place=area["what"], job=room["job"], was=room["was"], wide=room["wide"], deep=room["deep"], things=things)
        room["things"] = [p for p in placed["things"] if p["id"] in known]
    kept(run, "rooms", rooms)


def concept(run):
    area, rooms, style = held(run, "area"), held(run, "rooms"), (run / "style.txt").read_text(encoding="utf-8").strip()
    known = {t["id"]: t for t in area["things"]}
    asset.gpu("comfy")
    for room in rooms:
        things = "; ".join(f"{p.get('count', 1)} × {known[p['id']]['name']}, {p['where']}" for p in room["things"])
        prompt = filled("world-concept", was=room["was"], what=area["what"], floor=area["floor"], wall=area["wall"], light=area["light"],
                        things=things, style=style, palette=area["palette"])
        high = round(1216 * (room["deep"] + WALL + 1) / (room["wide"] + 2) / 16) * 16
        began = time.time()
        for spot, picture in enumerate(asset.draw("tile", prompt, (1216, high), 46, 4)):
            picture.convert("RGB").save(run / f"{room['id']}.concept.{spot}.png")
        print("concept", room["id"], round(time.time() - began, 1), "s", flush=True)
        room["prompt"] = prompt
    kept(run, "rooms", rooms)


def crossable(room, laid):
    blocked = set()
    for thing in laid:
        if thing["sits"] == "floor" and not thing["person"]:
            blocked |= {(thing["col"] + step, thing["row"]) for step in range(thing["wide"])}
        if thing["sits"] == "ground" and thing["harm"]:
            blocked |= {tuple(cell) for cell in thing["cells"]}
    starts = [(0, row) for row in range(room["deep"]) if (0, row) not in blocked]
    seen, queue = set(starts), deque(starts)
    while queue:
        col, row = queue.popleft()
        if col == room["wide"] - 1:
            return True
        for nxt in ((col + 1, row), (col - 1, row), (col, row + 1), (col, row - 1)):
            if 0 <= nxt[0] < room["wide"] and 0 <= nxt[1] < room["deep"] and nxt not in blocked and nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return False


def gridded(room, seen, known):
    left, top, right, bottom = seen["floor"]
    across, down = max(right - left, 1) / room["wide"], max(bottom - top, 1) / room["deep"]
    laid = []
    for found in seen["things"]:
        thing = known.get(found["id"])
        if thing is None:
            continue
        l, t, r, b = found["box"]
        entry = {"id": thing["id"], "sits": thing["sits"], "person": bool(thing.get("person")), "glows": bool(thing.get("glows")),
                 "harm": any(word in thing["name"].lower() + thing["why"].lower() for word in ("lava", "magma", "molten", "fire", "steam", "burn", "hurt", "acid", "spike", "poison")),
                 "wide": max(1, min(int(thing.get("wide", 1)), room["wide"])), "tall": max(1, int(thing.get("tall", 1)))}
        if thing["sits"] == "ground":
            cols = range(max(0, round((l - left) / across)), min(room["wide"], max(round((r - left) / across), round((l - left) / across) + 1)))
            rows = range(max(0, round((t - top) / down)), min(room["deep"], max(round((b - top) / down), round((t - top) / down) + 1)))
            entry["cells"] = [[c, w] for c in cols for w in rows]
            if not entry["cells"]:
                continue
        else:
            entry["col"] = int(min(max(((l + r) / 2 - left) / across - entry["wide"] / 2 + 0.5, 0), room["wide"] - entry["wide"]))
            entry["row"] = -1 if thing["sits"] == "wall" else int(min(max((b - top) / down - 0.5, 0), room["deep"] - 1))
        laid.append(entry)
    return laid


def read(run):
    area, rooms = held(run, "area"), held(run, "rooms")
    known = {t["id"]: t for t in area["things"]}
    asset.gpu("llm")
    for room in rooms:
        listed = "; ".join(f"{p['id']}: {known[p['id']]['name']}" for p in room["things"])
        wanted = {p["id"] for p in room["things"]}
        best = None
        for spot in range(4):
            picture = Image.open(run / f"{room['id']}.concept.{spot}.png")
            box = io.BytesIO()
            picture.save(box, "PNG")
            try:
                seen = answered("world-read", "data:image/png;base64," + base64.b64encode(box.getvalue()).decode(), things=listed)
                laid = gridded(room, seen, known)
            except (ValueError, KeyError, TypeError):
                continue
            score = (crossable(room, laid), len(wanted & {t["id"] for t in laid}))
            print("read", room["id"], spot, "crossable" if score[0] else "blocked", score[1], "of", len(wanted), flush=True)
            if best is None or score > best[0]:
                best = (score, spot, seen, laid)
        room["concept"], room["seen"], room["laid"], room["crossable"] = best[1], best[2], best[3], best[0][0]
    kept(run, "rooms", rooms)


def asks(run):
    area, rooms, style = held(run, "area"), held(run, "rooms"), (run / "style.txt").read_text(encoding="utf-8").strip()
    look = f"{style}, {area['palette']}"
    used = {t["id"] for room in rooms for t in room["laid"]}
    out = []
    for thing in area["things"]:
        if thing["id"] not in used:
            continue
        if thing["sits"] == "ground":
            out.append({"id": thing["id"], "kind": "sprite", "subject": thing["name"] + ", lying flat on the ground", "style": look, "details": {"view": "top-down, from directly above"}})
        elif thing["sits"] == "wall":
            out.append({"id": thing["id"], "kind": "sprite", "subject": thing["name"] + ", made to be fixed flat against a wall", "style": look, "details": {"view": "front"}})
        else:
            out.append({"id": thing["id"], "kind": "actor" if thing.get("person") else "sprite", "subject": thing["name"], "style": look, "details": {"view": "3/4 top-down"}})
    kept(run, "requests", [{"game": run.name, **ask} for ask in out])
    print(len(out), "asks", flush=True)


def ground(run):
    area, style = held(run, "area"), (run / "style.txt").read_text(encoding="utf-8").strip()
    (run / "ground").mkdir(exist_ok=True)
    asset.gpu("comfy")
    asset.TILE_CONTRAST = 30.0
    for name in ("floor", "walltop"):
        picture = asset.draw("tile", filled("world-" + name, floor=area["floor"], wall=area["wall"], style=style, palette=area["palette"]), (768, 768), 46, 1)[0]
        asset.tile(picture, False).save(run / "ground" / f"{name}.png")
    strip = asset.draw("tile", filled("world-wall", wall=area["wall"], style=style, palette=area["palette"]), (1216, 400), 46, 1)[0].convert("RGB")
    strip.save(run / "ground" / "wall.png")


def spread(tile, size, span):
    tile = tile.convert("RGB").resize((span, span), Image.LANCZOS)
    out = Image.new("RGB", size)
    for x in range(0, size[0], span):
        for y in range(0, size[1], span):
            out.paste(tile, (x, y))
    return out


def faced(strip, wide, high):
    strip = strip.resize((round(strip.width * high / strip.height), high), Image.LANCZOS)
    out = Image.new("RGB", (wide, high))
    for turn, x in enumerate(range(0, wide, strip.width)):
        out.paste(strip if turn % 2 == 0 else strip.transpose(Image.FLIP_LEFT_RIGHT), (x, 0))
    return out


def build(run):
    rooms = held(run, "rooms")
    drawn = {path.stem: Image.open(path).convert("RGBA") for path in (run / "art" / "assets").glob("*.webp")}
    floor, walltop, wall = (Image.open(run / "ground" / f"{name}.png") for name in ("floor", "walltop", "wall"))
    for room in rooms:
        wide, deep = room["wide"], room["deep"]
        size = ((wide + 2) * T, (deep + WALL + 2) * T)
        ox, oy = T, (WALL + 1) * T
        scene = Image.eval(spread(walltop, size, 2 * T), lambda v: v * 3 // 5)
        scene.paste(spread(floor, (wide * T, deep * T), 3 * T), (ox, oy))
        scene.paste(faced(wall, wide * T, WALL * T), (ox, T))
        mid = oy + (deep // 2 - 1) * T
        for x in (0, ox + wide * T):
            scene.paste(spread(floor, (T, 2 * T), 3 * T), (x, mid))
        shade = Image.new("L", size, 0)
        pen = ImageDraw.Draw(shade)
        pen.rectangle((ox, oy, ox + wide * T, oy + T // 3), fill=150)
        pen.rectangle((ox, oy, ox + T // 5, oy + deep * T), fill=110)
        pen.rectangle((ox + wide * T - T // 5, oy, ox + wide * T, oy + deep * T), fill=110)
        pen.rectangle((0, mid, T // 2, mid + 2 * T), fill=200)
        pen.rectangle((size[0] - T // 2, mid, size[0], mid + 2 * T), fill=200)
        scene = Image.composite(Image.new("RGB", size), scene, shade.filter(ImageFilter.GaussianBlur(T // 5)))
        light = np.zeros((size[1], size[0], 3), float)
        yy, xx = np.mgrid[0:size[1], 0:size[0]]

        def glow(x, y, reach, colour):
            light[:] += np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * (reach * T) ** 2))[..., None] * np.array(colour)

        scene = scene.convert("RGBA")
        for thing in (t for t in room["laid"] if t["sits"] == "ground" and t["id"] in drawn):
            cols, rows = [c for c, _ in thing["cells"]], [r for _, r in thing["cells"]]
            box = (ox + min(cols) * T - T // 8, oy + min(rows) * T - T // 8, ox + (max(cols) + 1) * T + T // 8, oy + (max(rows) + 1) * T + T // 8)
            scene.alpha_composite(drawn[thing["id"]].resize((box[2] - box[0], box[3] - box[1]), Image.LANCZOS), box[:2])
            if thing["glows"]:
                for col, row in thing["cells"]:
                    glow(ox + (col + 0.5) * T, oy + (row + 0.5) * T, 1.2, (0.5, 0.28, 0.1))
        solid = [t for t in room["laid"] if t["sits"] != "ground" and t["id"] in drawn]
        for thing in sorted(solid, key=lambda t: t["row"]):
            picture = drawn[thing["id"]]
            if thing["sits"] == "wall":
                scale = min(thing["wide"] * T / picture.width, (WALL - 0.3) * T / picture.height)
            else:
                scale = min(thing["wide"] * T / picture.width, (thing["tall"] + 0.5) * T / picture.height) * 1.25
            picture = picture.resize((max(1, round(picture.width * scale)), max(1, round(picture.height * scale))), Image.LANCZOS)
            cx = ox + (thing["col"] + thing["wide"] / 2) * T
            foot = oy - T // 8 if thing["sits"] == "wall" else oy + (thing["row"] + 0.9) * T
            if thing["sits"] == "floor":
                shadow = Image.new("RGBA", size, (0, 0, 0, 0))
                ImageDraw.Draw(shadow).ellipse((cx - picture.width * 0.45, foot - picture.width * 0.14, cx + picture.width * 0.45, foot + picture.width * 0.14), fill=(0, 0, 0, 150))
                scene.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6)))
            scene.alpha_composite(picture, (round(cx - picture.width / 2), round(foot - picture.height)))
            if thing["glows"]:
                glow(cx, foot - picture.height / 2, 1.8, (0.9, 0.6, 0.35))
        scene.convert("RGB").save(run / f"{room['id']}.unlit.png")
        lit = np.asarray(scene.convert("RGB"), float) * np.clip(np.array([0.5, 0.52, 0.6]) + light, 0, 1.4)
        Image.fromarray(np.clip(lit, 0, 255).astype("uint8")).save(run / f"{room['id']}.built.png")
        print("built", room["id"], [t["id"] for t in room["laid"] if t["id"] not in drawn], flush=True)


if __name__ == "__main__":
    {"plan": plan, "concept": concept, "read": read, "asks": asks, "ground": ground, "build": build}[sys.argv[2]](Path(sys.argv[1]))
    if sys.argv[2] in ("concept", "ground"):
        asset.gpu("llm")
