"""Lab: show Flash-Next each render beside the request it was drawn for, and record whether it says the render matches and is whole."""
import base64, io, json, re, sys, urllib.request
from pathlib import Path
from PIL import Image

HERE = Path(__file__).parent
QUESTION = (HERE / "prompts/judge.txt").read_text(encoding="utf-8")
URL, MODEL = "http://localhost:5001/v1/chat/completions", "qwen3.8-flash-next-basalt"


def data_url(im):
    held = io.BytesIO()
    im.convert("RGB").save(held, "PNG")
    return "data:image/png;base64," + base64.b64encode(held.getvalue()).decode()


def framed(path):
    im = Image.open(path).convert("RGBA")
    im = im.crop(im.getbbox())
    side = round(max(im.size) * 1.24)
    page = Image.new("RGBA", (side, side), (128, 128, 128, 255))
    page.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    return data_url(page.resize((768, 768), Image.LANCZOS))


def ask(text, image=None):
    content = [{"type": "text", "text": text}] + ([{"type": "image_url", "image_url": {"url": image}}] if image else [])
    body = {"model": MODEL, "messages": [{"role": "user", "content": content}], "max_tokens": 1500, "temperature": 0}
    request = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(request, timeout=900))["choices"][0]["message"].get("content") or ""


def verdict(answer):
    found = re.search(r"\{.*\}", answer, re.S)
    try:
        return json.loads(found.group(0)) if found else {"unparsed": answer}
    except ValueError:
        return {"unparsed": answer}


def judge(path, subject):
    return verdict(ask(QUESTION.replace("{subject}", subject), framed(path)))


if __name__ == "__main__":
    jobs = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    with open(sys.argv[2], "w", encoding="utf-8") as out:
        for job in jobs:
            row = {"name": job["name"], **judge(job["path"], job["subject"])}
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            print(json.dumps(row, ensure_ascii=False), flush=True)
