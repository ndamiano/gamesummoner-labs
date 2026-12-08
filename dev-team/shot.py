"""Loads a game folder in a headless page, runs js in it and saves what the screen shows.
Reads {"root", "js", "out"} on stdin and prints {"ok", "result", "errors"}."""
import json
import sys
from pathlib import Path

from maestro.codegen import error_gate

_RUN = "src => new (Object.getPrototypeOf(async function () {}).constructor)(src)()"


def shoot(root, js, out):
    from playwright.sync_api import sync_playwright
    errors, blocked, found = [], [], {"ok": True}
    with error_gate._serve(root) as base, sync_playwright() as pw:
        browser = error_gate._browser(pw)
        try:
            page = error_gate._open(browser, base, errors, blocked, settle=False)
            if page is None:
                return {"ok": False, "error": "the page did not load: " + errors[0]["message"]}
            try:
                page.wait_for_function("window.__game", timeout=10_000)
            except Exception:
                found["note"] = "window.__game never appeared within 10 s of load, so js did not run"
            if js and "note" not in found:
                try:
                    found["result"] = page.evaluate(_RUN, js)
                except Exception as e:
                    found["script error"] = str(e)[:400]
            page.wait_for_timeout(500)
            page.screenshot(path=out)
        finally:
            browser.close()
    found["errors"] = [e["message"].splitlines()[0][:200] for e in error_gate.dedup(errors)]
    return found


if __name__ == "__main__":
    req = json.load(sys.stdin)
    try:
        answer = shoot(Path(req["root"]), req["js"], req["out"])
    except Exception as e:
        answer = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    json.dump(answer, sys.stdout)
