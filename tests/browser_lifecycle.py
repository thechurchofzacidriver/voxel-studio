#!/usr/bin/env python3
"""Browser-level regression tests for the game/studio lifecycle bridge."""
import functools
import http.server
import os
import threading
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
server = http.server.ThreadingHTTPServer(
    ("127.0.0.1", 0),
    functools.partial(http.server.SimpleHTTPRequestHandler, directory=ROOT),
)
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_port}/index.html#s=0"
failures = 0

def check(condition, label):
    global failures
    if condition:
        print("PASSED", label)
    else:
        failures += 1
        print("FAILED", label)

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(args=[
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist",
        ])
        page = browser.new_page(viewport={"width": 1000, "height": 760})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(URL)
        page.wait_for_function("!!window.__voxelModes && !!window.__studio", timeout=30000)
        check(page.evaluate("__voxelModes.snapshot().current") == "game",
              "app starts in game mode")

        # Test a running game round trip.
        if page.locator("#btnPause").inner_text().strip() == "ادامه":
            page.evaluate("document.querySelector('#btnPause').click()")
        original_shape = page.evaluate("__studio.game.shape")
        page.evaluate("""() => {
          const root = document.createElement('section');
          root.id = 'lifecycle-studio-root';
          root.textContent = 'Studio lifecycle test surface';
          root.style.cssText = 'min-width:240px;min-height:120px';
          root.hidden = true;
          document.body.appendChild(root);
          window.__lifecycleCalls = [];
          window.__voxelModes.registerStudio(root, {
            activate: () => window.__lifecycleCalls.push('activate'),
            resume: () => window.__lifecycleCalls.push('resume'),
            suspend: () => window.__lifecycleCalls.push('suspend')
          });
        }""")
        page.evaluate("() => window.__voxelModes.switchTo('studio')")
        check(page.evaluate("__voxelModes.snapshot().current") == "studio",
              "switch enters studio")
        check(page.locator("#btnPause").inner_text().strip() == "ادامه",
              "switch suspends a running game")
        check(page.locator("#lifecycle-studio-root").is_visible(),
              "studio root becomes visible")
        page.evaluate("() => window.__voxelModes.switchTo('game')")
        check(page.locator("#btnPause").inner_text().strip() == "مکث",
              "return restores running game state")
        check(page.evaluate("__studio.game.shape") == original_shape,
              "round trip preserves selected game shape")

        # Revisit studio: resume, not a second activation.
        page.evaluate("() => window.__voxelModes.switchTo('studio')")
        page.evaluate("() => window.__voxelModes.switchTo('game')")
        calls = page.evaluate("__lifecycleCalls")
        check(calls == ["activate", "suspend", "resume", "suspend"],
              "studio resumes on revisit without reactivation")

        # Test that an already-paused game remains paused after the round trip.
        if page.locator("#btnPause").inner_text().strip() != "ادامه":
            page.evaluate("document.querySelector('#btnPause').click()")
        page.evaluate("() => window.__voxelModes.switchTo('studio')")
        page.evaluate("() => window.__voxelModes.switchTo('game')")
        check(page.locator("#btnPause").inner_text().strip() == "ادامه",
              "round trip preserves an already-paused game")

        # A failed studio activation must roll the game back to its prior state.
        page.reload()
        page.wait_for_function("!!window.__voxelModes && !!window.__studio", timeout=30000)
        if page.locator("#btnPause").inner_text().strip() == "ادامه":
            page.evaluate("document.querySelector('#btnPause').click()")
        page.evaluate("""() => {
          const root = document.createElement('section');
          root.id = 'failing-studio-root';
          root.textContent = 'Failing studio test surface';
          root.style.cssText = 'min-width:240px;min-height:120px';
          root.hidden = true;
          document.body.appendChild(root);
          window.__voxelModes.registerStudio(root, {
            activate: () => { throw new Error('intentional activation failure'); }
          });
        }""")
        result = page.evaluate("""async () => {
          try { await window.__voxelModes.switchTo('studio'); return 'unexpected-success'; }
          catch (error) { return error.message; }
        }""")
        check(result == "intentional activation failure",
              "activation failure is surfaced")
        check(page.evaluate("__voxelModes.snapshot().current") == "game",
              "failed activation rolls back to game mode")
        check(page.locator("#btnPause").inner_text().strip() == "مکث",
              "rollback restores the running game")
        check(not errors, f"no uncaught browser errors: {errors[:3]}")
        browser.close()
finally:
    server.shutdown()

raise SystemExit(1 if failures else 0)
