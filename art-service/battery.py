"""Lab: draw a test battery of real image requests from past game runs, a few from each of many different games.

    venv/bin/python labs/art-service/battery.py <games> <per game> <out.json> [battery whose games to leave out]

Each request keeps the tool call's own fields (id, kind, subject, style, details) plus the game it came from."""
import json, random, sys
from collections import Counter, defaultdict
from pathlib import Path

RUNS = Path.home() / "output/runs"
WANT = {"actor": 2, "sprite": 3, "tile": 2, "scene": 1}


def said(view):
    view = (view or "").lower()
    for key in ("3/4", "top", "side", "front", "iso"):
        if key in view:
            return key
    return "other" if view else "none"


if __name__ == "__main__":
    count, each, rng = int(sys.argv[1]), int(sys.argv[2]), random.Random(11)
    skip = {r["game"] for r in json.loads(Path(sys.argv[4]).read_text(encoding="utf-8"))} if len(sys.argv) > 4 else set()
    games = {}
    for path in sorted(RUNS.glob("*/game/assets.json")):
        try:
            images = [i for i in json.loads(path.read_text(encoding="utf-8")).get("images", []) if i.get("kind") in WANT and i.get("subject") and i.get("style")]
        except ValueError:
            continue
        if len(images) >= 5 and path.parts[-3] not in skip:
            games[path.parts[-3]] = images
    by_view, seen_styles = defaultdict(list), set()
    for game, images in games.items():
        style = images[0]["style"]
        if style in seen_styles:
            continue
        seen_styles.add(style)
        views = Counter(said((i.get("details") or {}).get("view")) for i in images)
        views.pop("none", None)
        by_view[views.most_common(1)[0][0] if views else "none"].append(game)
    chosen = []
    while len(chosen) < count and any(by_view.values()):
        for view in sorted(by_view):
            if by_view[view] and len(chosen) < count:
                chosen.append(by_view[view].pop(rng.randrange(len(by_view[view]))))
    out = []
    for game in chosen:
        pool = defaultdict(list)
        for image in games[game]:
            pool[image["kind"]].append(image)
        picked = []
        for kind, want in WANT.items():
            rng.shuffle(pool[kind])
            picked += pool[kind][:want]
        rest = [i for i in games[game] if i not in picked]
        rng.shuffle(rest)
        for image in (picked + rest)[:each]:
            out.append({"game": game, "id": f"{game[:6]}-{image['id']}", "kind": image["kind"], "subject": image["subject"], "style": image["style"],
                        "details": image.get("details")})
    Path(sys.argv[3]).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(chosen), "games", len(out), "requests", Counter(r["kind"] for r in out), {v: len(g) for v, g in by_view.items()})
