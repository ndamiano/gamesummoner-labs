"""Lab: try a camera question on pictures whose camera is known, and count how often Flash-Next agrees.

    venv/bin/python labs/art-service/eyes_eval.py <question name> <think|nothink>

Known level: Nick's 50 "no" and the ten hero-30deg seeds. Known above: the hero a, b, d and g seeds. Nick's 7 "yes" are listed apart: they are pickups he called not in the world."""
import json, sys, time, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw
from judge import URL, MODEL, data_url, verdict

HERE = Path(__file__).parent


def cases():
    labels = json.loads((HERE / "out/labels-camera.json").read_text())
    paths = {j["name"]: j["path"] for j in json.loads((HERE / "out/known.json").read_text())}
    out = [(name, paths[name], "level" if said == "bad" else "nick-yes") for name, said in labels.items()]
    out += [(f"hero-30deg.{s}", HERE / f"out/seeds/hero-30deg.{s}.png", "level") for s in range(41, 51)]
    for letter, count in (("a", 5), ("b", 5), ("d", 5), ("g", 8)):
        out += [(f"hero-{letter}.{s}", HERE / f"out/seeds/hero-{letter}.{s}.png", "above") for s in range(41, 41 + count)]
    return out


def panel(path, side=512):
    im = Image.open(path).convert("RGBA")
    im = im.crop(im.getbbox())
    page = Image.new("RGBA", (side, side), (128, 128, 128, 255))
    im.thumbnail((side - 60, side - 60))
    page.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    return page


def shown(question, path):
    if question != "eyes-ref":
        return data_url(panel(path, 768))
    page = Image.new("RGBA", (1536, 512), (128, 128, 128, 255))
    for n, (letter, each) in enumerate((("A", HERE / "out/seeds/hero-30deg.44.png"), ("B", HERE / "out/seeds/hero-g.46.png"), ("C", path))):
        page.alpha_composite(panel(each), (n * 512, 0))
        ImageDraw.Draw(page).text((n * 512 + 14, 8), letter, fill="white", font_size=44)
    return data_url(page)


def ask(text, image, think):
    body = {"model": MODEL, "max_tokens": 1500, "temperature": 0,
            "messages": [{"role": "user", "content": [{"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": image}}]}]}
    if not think:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    request = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(request, timeout=900))["choices"][0]["message"].get("content") or ""


if __name__ == "__main__":
    question, think = sys.argv[1], sys.argv[2] == "think"
    text = (HERE / "prompts" / f"{question}.txt").read_text(encoding="utf-8")
    skip = {"hero-30deg.44", "hero-g.46"} if question == "eyes-ref" else set()
    began, rows = time.time(), []
    with open(HERE / f"out/eyes-{question}-{sys.argv[2]}.jsonl", "w", encoding="utf-8") as out:
        for name, path, known in cases():
            if name in skip:
                continue
            said = verdict(ask(text, shown(question, path), think))
            above = said.get("camera") in ("above", "B")
            rows.append((name, known, above))
            out.write(json.dumps({"name": name, "known": known, "above": above, **said}, ensure_ascii=False) + "\n")
    for known in ("level", "above", "nick-yes"):
        group = [r for r in rows if r[1] == known]
        print(known, "| said above", sum(r[2] for r in group), "of", len(group))
    print("wrong:", [r[0] for r in rows if (r[1] == "level" and r[2]) or (r[1] == "above" and not r[2])])
    print(round((time.time() - began) / len(rows), 2), "s a picture")
