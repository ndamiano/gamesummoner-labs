"""Lab: a phone page that shows each known picture with its request and records Nick's yes or no to one question.

    venv/bin/python labs/art-service/label.py <port> <labels file in out/> <question> [jobs file in out/]

A job is a name, a picture path and its subject, with an optional note and a show of cutout, dark, tile or full."""
import io, json, random, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from PIL import Image

HERE = Path(__file__).parent
JOBS = json.loads((HERE / "out" / (sys.argv[4] if len(sys.argv) > 4 else "known.json")).read_text(encoding="utf-8"))
if len(sys.argv) < 5:
    random.Random(7).shuffle(JOBS)
HELD = HERE / "out" / sys.argv[2]
QUESTION = sys.argv[3]
PAGE = (HERE / "label.html").read_bytes()


def labels():
    return json.loads(HELD.read_text(encoding="utf-8")) if HELD.exists() else {}


def picture(job):
    im = Image.open(job["path"]).convert("RGBA")
    show = job.get("show", "cutout")
    if show == "tile":
        laid = Image.new("RGBA", (im.width * 3, im.height * 3))
        for spot in range(9):
            laid.paste(im, (spot % 3 * im.width, spot // 3 * im.height))
        im = laid
    elif show != "full":
        im = im.crop(im.getbbox())
    side = round(max(im.size) * (1.0 if show == "tile" else 1.1))
    page = Image.new("RGBA", (side, side), (24, 24, 28, 255) if show == "dark" else (128, 128, 128, 255))
    page.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    held = io.BytesIO()
    page.convert("RGB").resize((900, 900), Image.LANCZOS).save(held, "JPEG", quality=90)
    return held.getvalue()


class Page(BaseHTTPRequestHandler):
    def send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/":
            return self.send(PAGE, "text/html; charset=utf-8")
        if self.path == "/jobs":
            done = labels()
            rows = [{"name": j["name"], "subject": j["subject"], "note": j.get("note", ""), "label": done.get(j["name"])} for j in JOBS]
            return self.send(json.dumps({"question": QUESTION, "jobs": rows}).encode(), "application/json")
        if self.path.startswith("/img/") and self.path[5:].isdigit() and int(self.path[5:]) < len(JOBS):
            return self.send(picture(JOBS[int(self.path[5:])]), "image/jpeg")
        self.send_error(404)

    def do_POST(self):
        said = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        if self.path != "/label" or said.get("name") not in {j["name"] for j in JOBS} or said.get("label") not in ("good", "bad"):
            return self.send_error(400)
        done = labels()
        done[said["name"]] = said["label"]
        HELD.write_text(json.dumps(done, indent=1), encoding="utf-8")
        self.send(b"{}", "application/json")

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(sys.argv[1])), Page).serve_forever()
