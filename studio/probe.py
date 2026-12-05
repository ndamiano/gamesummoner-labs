"""Loads a game folder in a headless page and finds whether it starts: errors on load, whether window.__game appears,
and whether a click in the middle, Enter, Space or a movement key changes the picture or window.__game.state.
Reads {"root"} on stdin and prints {"ok", "loaded", "game", "steps", "moved", "errors"}."""
import json
import sys
from pathlib import Path

from maestro.codegen import error_gate

KEYS = ("Enter", "Space", "ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp", "KeyD", "KeyS", "KeyA", "KeyW")
_STATE = "(() => { try { return JSON.stringify(window.__game.state) } catch (e) { return '' } })()"


def probe(root):
    from playwright.sync_api import sync_playwright
    errors, blocked = [], []
    found = {"ok": True, "loaded": False, "game": False, "steps": False, "moved": False}
    with error_gate._serve(root) as base, sync_playwright() as pw:
        browser = error_gate._browser(pw)
        try:
            page = error_gate._open(browser, base, errors, blocked, settle=False)
            if page is not None:
                found["loaded"] = True
                try:
                    page.wait_for_function("window.__game", timeout=10_000)
                    found["game"] = True
                    found["steps"] = page.evaluate("typeof window.__game.step === 'function'")
                except Exception:
                    pass
                page.wait_for_timeout(500)
                seen = lambda: (page.screenshot(), page.evaluate(_STATE))
                before = seen()
                presses = [lambda: page.mouse.click(error_gate.VIEWPORT["width"] // 2, error_gate.VIEWPORT["height"] // 2),
                           *(lambda key=key: page.keyboard.press(key, delay=120) for key in KEYS)]
                for press in presses:
                    press()
                    page.wait_for_timeout(250)
                    if seen() != before:
                        found["moved"] = True
                        break
        finally:
            browser.close()
    found["errors"] = [e["message"].splitlines()[0][:200] for e in error_gate.dedup(errors)]
    return found


if __name__ == "__main__":
    try:
        answer = probe(Path(json.load(sys.stdin)["root"]))
    except Exception as e:
        answer = {"ok": False, "error": f"{type(e).__name__}: {e}"}
    json.dump(answer, sys.stdout)
