"""Lab: have the language model decide what one area of a game is as a place, then furnish one room of it, leaving a room.json for room.py to draw.

    venv/bin/python labs/art-service/chain.py <run dir with game.txt, area.txt, room.txt and style.txt>

Wants Flash-Next on 5001 with the card to itself. The wording in prompts/area.txt and prompts/room-brief.txt is a draft."""
import json, sys, time
from pathlib import Path
import asset

HERE = Path(__file__).parent


def answered(name, said):
    text = (HERE / "prompts" / f"{name}.txt").read_text(encoding="utf-8").strip()
    for key, value in said.items():
        text = text.replace("{" + key + "}", value)
    began = time.time()
    got = asset.ask(text, None, 3000)
    print(name, round(time.time() - began, 1), "s", flush=True)
    return json.loads(got[got.index("{"):got.rindex("}") + 1])


if __name__ == "__main__":
    run = Path(sys.argv[1])
    given = {name: (run / f"{name}.txt").read_text(encoding="utf-8").strip() for name in ("game", "area", "room", "style")}
    area = answered("area", {"game": given["game"], "area": given["area"]})
    (run / "area.json").write_text(json.dumps(area, indent=1, ensure_ascii=False), encoding="utf-8")
    room = answered("room-brief", {"area": json.dumps(area, ensure_ascii=False), "room": given["room"]})
    room["style"] = given["style"] + ", " + area["palette"]
    (run / "room.json").write_text(json.dumps(room, indent=1, ensure_ascii=False), encoding="utf-8")
