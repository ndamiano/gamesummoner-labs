"""Renders one HTML page of a game folder in a headless page, at the size the game is shown at, and saves the picture.
Reads {"root", "path", "out"} on stdin and prints {"ok", "errors"}."""
import json
import sys
from pathlib import Path

from maestro.codegen import error_gate


def render(root, path, out):
    from playwright.sync_api import sync_playwright
    errors = []
    with error_gate._serve(root) as base, sync_playwright() as pw:
        browser = error_gate._browser(pw)
        try:
            page = browser.new_page(viewport=error_gate.VIEWPORT)
            page.on("pageerror", lambda e: errors.append(str(e).splitlines()[0][:200]))
            page.goto(f"{base}/{path}", wait_until="load", timeout=20_000)
            page.wait_for_timeout(300)
            page.screenshot(path=out)
        finally:
            browser.close()
    return {"ok": True, "errors": errors}


if __name__ == "__main__":
    req = json.load(sys.stdin)
    try:
        answer = render(Path(req["root"]), req["path"], req["out"])
    except Exception as e:
        answer = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    json.dump(answer, sys.stdout)
