"""Lab: a phone page that shows every candidate drawn for one request in a blind shuffled order and records which one Nick picks, or none.

    venv/bin/python labs/art-service/pick.py <port> <picks file in out/> <run dir>...

Only sprite requests have candidates. A pick is the candidate's path, so it can be set beside the one the workflow chose."""
import io, json, random, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from PIL import Image

HERE = Path(__file__).parent
HELD = HERE / "out" / sys.argv[2]
PAGE = (HERE / "pick.html").read_bytes()


def gathered(runs):
    jobs = []
    for run in runs:
        state = json.loads((HERE / run / "state.json").read_text(encoding="utf-8"))
        for name, entry in state.items():
            if entry["way"] != "sprite":
                continue
            paths = [drawn["path"] for batch in entry["rounds"] for drawn in batch]
            random.Random(name).shuffle(paths)
            asked = (entry.get("details") or {}).get("view") or "none"
            jobs.append({"name": f"{Path(run).name}/{name}", "paths": paths, "subject": entry["subject"],
                         "note": f"kind {entry['kind']} · view asked: {asked} · camera used: {entry['view']} · style: {entry['style']}"})
    random.Random(7).shuffle(jobs)
    return jobs


JOBS = gathered(sys.argv[3:])


def picks():
    return json.loads(HELD.read_text(encoding="utf-8")) if HELD.exists() else {}


def picture(path, side):
    im = Image.open(HERE / path).convert("RGBA")
    im = im.crop(im.getbbox() or (0, 0, 1, 1))
    edge = round(max(im.size) * 1.1)
    page = Image.new("RGBA", (edge, edge), (128, 128, 128, 255))
    page.alpha_composite(im, ((edge - im.width) // 2, (edge - im.height) // 2))
    held = io.BytesIO()
    page.convert("RGB").resize((side, side), Image.LANCZOS).save(held, "JPEG", quality=88)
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
            done = picks()
            rows = []
            for job in JOBS:
                said = done.get(job["name"])
                rows.append({"name": job["name"], "subject": job["subject"], "note": job["note"], "count": len(job["paths"]),
                             "pick": None if said is None else -1 if said == "none" else job["paths"].index(said)})
            return self.send(json.dumps(rows).encode(), "application/json")
        parts = self.path.strip("/").split("/")
        if len(parts) == 4 and parts[0] == "img" and parts[1] in ("small", "big") and parts[2].isdigit() and parts[3].isdigit():
            job, spot = int(parts[2]), int(parts[3])
            if job < len(JOBS) and spot < len(JOBS[job]["paths"]):
                return self.send(picture(JOBS[job]["paths"][spot], 900 if parts[1] == "big" else 320), "image/jpeg")
        self.send_error(404)

    def do_POST(self):
        said = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        job = next((j for j in JOBS if j["name"] == said.get("name")), None)
        spot = said.get("pick")
        if self.path != "/pick" or job is None or not isinstance(spot, int) or not -1 <= spot < len(job["paths"]):
            return self.send_error(400)
        done = picks()
        done[job["name"]] = "none" if spot < 0 else job["paths"][spot]
        HELD.write_text(json.dumps(done, indent=1), encoding="utf-8")
        self.send(b"{}", "application/json")

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(sys.argv[1])), Page).serve_forever()
