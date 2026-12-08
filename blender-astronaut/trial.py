"""Asks one local model to write a Blender script that builds and animates an astronaut, runs it in a sandbox, shows the
model what three.js makes of the file, and lets it revise. Every round's script, log and picture is kept in <out>/.
With a mesh, the model is instead shown that mesh and asked to rig and animate it (rig_task.txt, rig_review.txt).
usage: trial.py <llama-swap model id, or an api entry of settings.json> <out folder name> [mesh.glb]"""
import base64
import functools
import http.server
import json
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "src"))
from maestro.codegen import error_gate

BLENDER = Path("/home/nick/tools/blender-5.1.2-linux-x64/blender")
VENDOR = REPO / "runtime/vendor"
ENDPOINT = "http://localhost:5001/v1/chat/completions"
ROUNDS = 10
REVIEWS = 3
DRAWS = 6
BLENDER_SECONDS = 180
MAX_TOKENS = 60000


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def text(name, **slots):
    out = (HERE / f"{name}.txt").read_text(encoding="utf-8").strip()
    for key, value in slots.items():
        out = out.replace("{" + key + "}", str(value))
    return out


def ask(model, messages):
    """A llama-swap model id is asked locally; an llm entry of settings.json that has an api block is asked there."""
    api = (json.loads((REPO / "src/config/settings.json").read_text(encoding="utf-8"))["llm"].get(model) or {})
    if "api" in api:
        url, headers = api["api"]["base_url"].rstrip("/") + "/chat/completions", {"authorization": "Bearer " + api["api"]["api_key"]}
        body = {"model": api["model"], "messages": messages, "max_tokens": MAX_TOKENS}
    else:
        url, headers, body = ENDPOINT, {}, {"model": model, "messages": messages, "max_tokens": MAX_TOKENS}
    request = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json", **headers})
    started = time.time()
    with urllib.request.urlopen(request, timeout=1800) as answer:
        said = json.loads(answer.read())
    message = said["choices"][0]["message"]
    usage = {**(said.get("usage") or {}), "finish": said["choices"][0].get("finish_reason")}
    return message.get("content") or "", usage, time.time() - started


def blender(folder, wrote, mesh=None, script="script.py"):
    """Runs folder/<script> in Blender with no network and nothing writable but the folder; a mesh is readable at $MESH."""
    given = ["--ro-bind", str(mesh), "/tmp/mesh.glb", "--setenv", "MESH", "/tmp/mesh.glb"] if mesh else []
    argv = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--tmpfs", str(Path.home()),
            "--ro-bind", str(BLENDER.parent), str(BLENDER.parent), "--dir", "/tmp/work", "--bind", str(folder), "/tmp/work", *given,
            "--setenv", "OUT", "/tmp/work", "--setenv", "HOME", str(Path.home()), "--unshare-net", "--unshare-pid",
            "--die-with-parent", str(BLENDER), "-b", "--factory-startup", "--python-exit-code", "1", "--python", f"/tmp/work/{script}"]
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=BLENDER_SECONDS)
    except subprocess.TimeoutExpired:
        return False, f"the script was still running after {BLENDER_SECONDS} seconds"
    log = (done.stdout + done.stderr).strip()
    (folder / "blender.log").write_text(log, encoding="utf-8")
    if done.returncode or (wrote and not (folder / wrote).exists()):
        return False, log[-3000:] + ("" if done.returncode else f"\n\n(the script finished and {wrote} was not written)")
    return True, log


def contents(path):
    raw = path.read_bytes()
    length = struct.unpack("<I", raw[12:16])[0]
    doc = json.loads(raw[20:20 + length])
    meshes = doc.get("meshes", [])
    lines = [f"{len(raw) // 1024} KB, {len(doc.get('nodes', []))} nodes, {len(meshes)} meshes, "
             f"{sum(len(m['primitives']) for m in meshes)} primitives, {len(doc.get('materials', []))} materials",
             f"skins: {len(doc.get('skins', []))}" + "".join(f" ({len(s['joints'])} joints)" for s in doc.get("skins", [])),
             "skinned meshes: " + str(sum(1 for n in doc.get("nodes", []) if "skin" in n and "mesh" in n)),
             "animations: " + (", ".join(f"{a.get('name')!r} ({len(a['channels'])} channels)" for a in doc.get("animations", [])) or "none")]
    return "\n".join(lines)


def picture(folder, file):
    for name in ("three.module.js", "GLTFLoader.js", "BufferGeometryUtils.js"):
        shutil.copy2(VENDOR / name, folder / name)
    shutil.copy2(HERE / "viewer.html", folder / "index.html")
    from playwright.sync_api import sync_playwright
    errors = []
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        browser = error_gate._browser(pw)
        try:
            page = browser.new_page(viewport=error_gate.VIEWPORT)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_address[1]}/index.html?file={file}")
            try:
                page.wait_for_function("window.__done", timeout=20_000)
            except Exception:
                return None, "three.js could not load the file: " + "; ".join(e[:200] for e in errors[:3])
            seen = page.evaluate("window.__done")
            for _ in range(DRAWS):
                page.wait_for_timeout(1500)
                if page.evaluate("window.__draw()"):
                    break
            page.locator("canvas").screenshot(path=str(folder / "sheet.png"))
        finally:
            browser.close()
            server.shutdown()
    return folder / "sheet.png", f"three.js sees it as {seen['size']} units (x, y up, z); clips (name, seconds, tracks): {seen['clips']}"


def shown(body, sheet):
    if sheet is None:
        return body
    url = "data:image/png;base64," + base64.b64encode(sheet.read_bytes()).decode()
    return [{"type": "text", "text": body}, {"type": "image_url", "image_url": {"url": url}}]


def given(out, mesh):
    """The first message of a rigging run: what Blender measures of the mesh, and a picture of it in three.js."""
    folder = out / "input"
    folder.mkdir(exist_ok=True)
    shutil.copy2(HERE / "measure.py", folder / "measure.py")
    shutil.copy2(mesh, folder / "input.glb")
    _, log = blender(folder, None, mesh, "measure.py")
    report = "\n".join(line[7:] for line in log.splitlines() if line.startswith("REPORT "))
    sheet, _ = picture(folder, "input.glb")
    return shown(text("rig_task", report=report), sheet)


def main(model, name, mesh=None):
    out = HERE / name
    out.mkdir(exist_ok=True)
    mesh = mesh and Path(mesh).resolve()
    wrote, review = ("rigged.glb", "rig_review") if mesh else ("astronaut.glb", "review")
    messages = [{"role": "user", "content": given(out, mesh) if mesh else text("task")}]
    record, reviews = [], 0
    for n in range(1, ROUNDS + 1):
        said, usage, seconds = ask(model, messages)
        messages.append({"role": "assistant", "content": said})
        row = {"round": n, "seconds": round(seconds, 1), "completion_tokens": usage.get("completion_tokens"), "finish": usage.get("finish")}
        found = re.findall(r"```python\n(.*?)(?:```|\Z)", said, re.S)
        if not found:
            row["said"] = said.strip()[:200]
            record.append(row)
            print(json.dumps(row), flush=True)
            break
        folder = out / f"round-{n:02d}"
        folder.mkdir(exist_ok=True)
        (folder / "script.py").write_text(found[-1], encoding="utf-8")
        ran, log = blender(folder, wrote, mesh)
        row["ran"] = ran
        if not ran:
            lines = [line for line in log.splitlines() if line.strip() and not line.startswith(("Error: script failed", "Blender quit"))]
            row["error"] = lines[-1][:200] if lines else "no output"
            messages.append({"role": "user", "content": text("error", log=log)})
        else:
            report = contents(folder / wrote)
            sheet, seen = picture(folder, wrote)
            row["glb"] = report + "\n" + seen
            if reviews >= REVIEWS:
                record.append(row)
                print(json.dumps(row), flush=True)
                break
            reviews += 1
            messages.append({"role": "user", "content": shown(text(review, report=report + "\n" + seen), sheet)})
        record.append(row)
        print(json.dumps(row), flush=True)
    (out / "record.json").write_text(json.dumps(record, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:4])
