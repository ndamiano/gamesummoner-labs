"""Lab: sheets of a run's finished assets, a game to a row, each with its view, whether it passed and its seconds.

    venv/bin/python labs/art-service/sheet.py <run dir> <sheet stem> [rows a page]"""
import json, sys
from collections import defaultdict
from pathlib import Path
from PIL import Image, ImageDraw
from asset import field

if __name__ == "__main__":
    state = json.loads((Path(sys.argv[1]) / "state.json").read_text(encoding="utf-8"))
    rows_a_page = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    games = defaultdict(list)
    for name, e in state.items():
        games[e["game"]].append((name, e))
    cell, cols = 250, max(len(g) for g in games.values())
    order = {"actor": 0, "sprite": 1, "tile": 2, "scene": 3}
    names = sorted(games)
    for page_number in range(0, len(names), rows_a_page):
        rows = names[page_number:page_number + rows_a_page]
        page = Image.new("RGB", (cols * cell, len(rows) * cell), (128, 128, 128))
        pen = ImageDraw.Draw(page)
        for r, game in enumerate(rows):
            for c, (name, e) in enumerate(sorted(games[game], key=lambda ne: (order[ne[1]["kind"]], ne[0]))):
                if "asset" not in e:
                    continue
                x, y = c * cell, r * cell
                im = Image.open(e["asset"]).convert("RGBA")
                if e.get("way", e["kind"]) == "tile":
                    im = field(im.convert("RGB"), 2, 2).convert("RGBA")
                if e.get("way") == "effect":
                    dark = Image.new("RGBA", im.size, (20, 20, 28, 255))
                    dark.alpha_composite(im)
                    im = dark
                im.thumbnail((cell - 12, cell - 44))
                page.paste(im, (x + (cell - im.width) // 2, y + 22 + (cell - 44 - im.height) // 2), im)
                pen.text((x + 4, y + 4), f"{name[:24]}  {e['seconds']['all']}s", fill="white")
                good = e.get("passed")
                pen.text((x + 4, y + cell - 18), f"{e['kind']}>{e.get('way', '')} {e['view']} {e['route'].get('body', '')[:4]}" + ("" if good else "  NOT PASSED"), fill=(150, 255, 150) if good else (255, 170, 150))
        page.save(f"{sys.argv[2]}-{page_number // rows_a_page + 1}.png")
    for kind in ("sprite", "actor", "tile", "scene"):
        group = [e for e in state.values() if e["kind"] == kind]
        if group:
            steps = sorted({s for e in group for s in e["seconds"]})
            print(kind, len(group), {s: round(sum(e["seconds"].get(s, 0) for e in group) / len(group), 2) for s in steps})
