"""Load a game folder at 960x640, run a plan of inputs, save a screenshot after each 'shot' step and print window.__game keys."""
import functools, http.server, json, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

game, plan, prefix = Path(sys.argv[1]), json.loads(sys.argv[2]), sys.argv[3]
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(game))
handler.log_message = lambda *a: None
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader"])
    page = browser.new_context(viewport={"width": 960, "height": 640}).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html", wait_until="load")
    n = 0
    for step in plan:
        op = step[0]
        if op == "wait": page.wait_for_timeout(step[1])
        elif op == "tap": page.keyboard.press(step[1])
        elif op == "click": page.mouse.click(step[1], step[2])
        elif op == "move": page.mouse.move(step[1], step[2])
        elif op == "js": print("js:", json.dumps(page.evaluate(step[1]))[:1500])
        elif op == "shot":
            page.screenshot(path=f"{prefix}_{n}.png"); n += 1
    browser.close()
server.shutdown()
print("errors:", errors[:5])
