"""3D models for the studio: runs a Blender script in a sandbox, and reports what a .glb holds, in words (its skin,
its animations, what Blender measures of it) and as one picture of it in three.js from four sides and through each
animation. model_measure.py is the script Blender runs to measure; model_view.html is the page that draws the picture."""
import functools
import http.server
import json
import shutil
import struct
import subprocess
import tempfile
import threading
from pathlib import Path

from maestro.codegen import error_gate

HERE = Path(__file__).resolve().parent
BLENDER = Path("/home/nick/tools/blender-5.1.2-linux-x64/blender")
VENDOR = HERE.parents[1] / "runtime/vendor"
SECONDS = 120
LOG_CHARS = 3000
DRAWS = 6
DRAW_MS = 500


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def blender(script, work, project=None):
    """Runs a script in Blender with no network, the home folder hidden, the project readable at $PROJECT and one
    writable folder at /tmp/out, where $OUT is the file it is to write. Answers whether it ran, and its log."""
    seen = ["--ro-bind", str(project), "/tmp/project", "--setenv", "PROJECT", "/tmp/project"] if project else []
    argv = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--tmpfs", str(Path.home()),
            "--ro-bind", str(BLENDER.parent), str(BLENDER.parent), "--ro-bind", str(script), "/tmp/script.py", *seen,
            "--dir", "/tmp/out", "--bind", str(work), "/tmp/out", "--setenv", "OUT", "/tmp/out/model.glb",
            "--setenv", "HOME", str(Path.home()), "--unshare-net", "--unshare-pid", "--die-with-parent",
            str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "--python", "/tmp/script.py"]
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=SECONDS)
    except subprocess.TimeoutExpired:
        return False, f"the script was still running after {SECONDS} seconds"
    return not done.returncode, (done.stdout + done.stderr).strip()


def is_glb(path):
    with open(path, "rb") as file:
        return file.read(4) == b"glTF"


def contents(path):
    raw = path.read_bytes()
    doc = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]])
    meshes = doc.get("meshes", [])
    return "\n".join([
        f"{len(raw) // 1024} KB, {len(meshes)} meshes, {len(doc.get('materials', []))} materials, {len(doc.get('images', []))} textures",
        "skeleton: " + (", ".join(f"{len(s['joints'])} bones" for s in doc.get("skins", [])) or "none"),
        "animations: " + (", ".join(repr(a.get("name")) for a in doc.get("animations", [])) or "none")])


def measured(glb):
    with tempfile.TemporaryDirectory() as work:
        shutil.copy2(glb, Path(work) / "model.glb")
        _, log = blender(HERE / "model_measure.py", work)
    return "\n".join(line[7:] for line in log.splitlines() if line.startswith("REPORT "))


def picture(glb, out):
    """Draws the model into out. Answers what three.js made of it, or None and why it could not load it."""
    errors = []
    with tempfile.TemporaryDirectory() as folder:
        for name in ("three.module.js", "GLTFLoader.js", "BufferGeometryUtils.js"):
            shutil.copy2(VENDOR / name, Path(folder) / name)
        shutil.copy2(HERE / "model_view.html", Path(folder) / "index.html")
        shutil.copy2(glb, Path(folder) / "model.glb")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=folder))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = error_gate._browser(pw)
            try:
                page = browser.new_page(viewport=error_gate.VIEWPORT)
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_address[1]}/index.html?file=model.glb")
                try:
                    page.wait_for_function("window.__done", timeout=20_000)
                except Exception:
                    return None, "three.js could not load the file: " + "; ".join(e[:200] for e in errors[:3])
                seen = page.evaluate("window.__done")
                for _ in range(DRAWS):
                    page.wait_for_timeout(DRAW_MS)
                    if page.evaluate("window.__draw()"):
                        break
                out.parent.mkdir(parents=True, exist_ok=True)
                page.locator("canvas").screenshot(path=str(out))
            finally:
                browser.close()
                server.shutdown()
    lines = [f"in three.js it is {seen['size'][0]} wide, {seen['size'][1]} tall, {seen['size'][2]} deep"]
    for name, seconds, tracks, moving, far in seen["clips"]:
        lines.append(f"animation {name!r}, {seconds} s, {moving} of its {tracks} tracks change"
                     + (" (the most each gets from where it starts: " + ", ".join(
                         f"{track} {most}" + ("°" if track.endswith(".quaternion") else "") for track, most in far) + ")" if far else ""))
    return out, "\n".join(lines)


def report(glb, out):
    """Everything view_model says of a .glb, and the picture if three.js could draw one."""
    sheet, seen = picture(glb, out)
    return "\n".join([contents(glb), seen, "Blender measures it as:", measured(glb)]), sheet
