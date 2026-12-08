"""Lab: turn a game folder's image manifest into requests for asset.py: the tool call's own fields for every image the game draws.

    venv/bin/python labs/art-service/game_requests.py <game dir> <requests.json>"""
import json, sys
from pathlib import Path
from loop import drawn_sizes

if __name__ == "__main__":
    game = Path(sys.argv[1])
    sizes = drawn_sizes(game)
    out = [{"game": game.parent.name, "id": i["id"], "file": i["file"], "kind": i["kind"], "subject": i["subject"], "style": i["style"], "details": i.get("details")}
           for i in json.loads((game / "assets.json").read_text(encoding="utf-8"))["images"] if i["file"] in sizes]
    Path(sys.argv[2]).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(out), "requests")
