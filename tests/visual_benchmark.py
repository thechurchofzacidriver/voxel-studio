#!/usr/bin/env python3
"""Capture a deterministic six-scene visual baseline for Voxel Studio.

Captures isolate the WebGL canvas by hiding overlapping DOM siblings before screenshotting.
Usage: python tests/visual_benchmark.py [output_dir]
Requires: playwright + Chromium. Uses software GL; screenshots are visual
references, not real-GPU performance measurements.
"""
import json
import os
import sys
import threading
import functools
import http.server
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1] if len(sys.argv) > 1 else "artifacts/visual"
os.makedirs(OUT, exist_ok=True)


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


server = http.server.ThreadingHTTPServer(
    ("127.0.0.1", 0),
    functools.partial(QuietHandler, directory=ROOT),
)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/index.html#s=0&m=0"
records = []
errors = []


def capture(page, slug, label, scene, expected_shape, expected_state):
    page.wait_for_function("""([shape, state]) =>
      window.__studio.game.shape === shape &&
      window.__studio.sim.state === state &&
      window.__studio.sim.settled === window.__studio.sim.n &&
      document.body.classList.contains('play') &&
      getComputedStyle(document.querySelector('#playbar')).display !== 'none'
    """, arg=[expected_shape, expected_state], timeout=90000)
    page.wait_for_timeout(1200)

    data = page.evaluate("""() => {
      const canvas = document.querySelector('#c');
      if (!(canvas instanceof HTMLCanvasElement)) throw new Error('WebGL canvas #c is missing');
      const rect = canvas.getBoundingClientRect();
      if (rect.width < 2 || rect.height < 2 || canvas.width < 2 || canvas.height < 2)
        throw new Error('WebGL canvas has invalid dimensions');
      return {
        shape: window.__studio.game.shape,
        shapeName: window.__studio.shapes[window.__studio.game.shape][0],
        particleCount: window.__studio.sim.n,
        simulationState: window.__studio.sim.state,
        settled: window.__studio.sim.settled,
        fpsEstimate: Number(window.__studio.fps.toFixed(1)),
        webglError: canvas.getContext('webgl2').getError(),
        viewport: [Math.round(rect.width), Math.round(rect.height)],
        pageViewport: [innerWidth, innerHeight],
        canvasBackingSize: [canvas.width, canvas.height],
        dpr: devicePixelRatio,
        mood: location.hash,
        playMode: document.body.classList.contains('play'),
        playbarVisible: getComputedStyle(document.querySelector('#playbar')).display !== 'none'
      };
    }""")
    if data["shape"] != expected_shape or data["simulationState"] != expected_state:
        raise RuntimeError(f"Unexpected capture state for {slug}: {data}")
    if data["settled"] != data["particleCount"] or not data["playMode"] or not data["playbarVisible"]:
        raise RuntimeError(f"Capture is not a stable play-mode frame for {slug}: {data}")

    data.update({
        "scene": scene,
        "file": f"{slug}.png",
        "label": label,
        "captureTarget": "#c",
        "captureKind": "webgl-canvas-only",
    })
    # Element screenshot deliberately excludes the page header, HUD and controls.
    page.locator("#c").screenshot(path=os.path.join(OUT, data["file"]), animations="disabled")
    records.append(data)
    print("CAPTURED", scene, data, flush=True)


try:
    with sync_playwright() as p:
        browser = p.chromium.launch(args=[
            "--use-angle=swiftshader",
            "--enable-unsafe-swiftshader",
            "--ignore-gpu-blocklist",
        ])
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            device_scale_factor=1,
            has_touch=False,
        )
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_function("!!window.__studio && !!window.__studio.morph", timeout=30000)
        page.wait_for_timeout(2500)

        if page.locator("#btnSkip").is_visible():
            page.locator("#btnSkip").click()
            page.wait_for_timeout(700)

        page.evaluate("""() => {
            const story = window.__studio.story;
            if (!story) throw new Error("Story controller is unavailable");
            story.peeks = 2;
            story.freeIdle = 0;
        }""")

        scenes = [
            (0, "math-surface", "Math surface"),
            (2, "fractal-menger", "Menger fractal"),
            (1, "living-coral", "Living coral"),
            (36, "curve-trefoil", "Trefoil curve"),
        ]
        for index, slug, label in scenes:
            page.evaluate("(index) => window.__studio.morph(index)", index)
            page.wait_for_function("window.__studio.sim.state === 0", timeout=90000)
            capture(page, slug, label, "formed", index, 0)

        page.evaluate("(index) => window.__studio.morph(index)", 2)
        page.wait_for_function("window.__studio.sim.state === 0", timeout=90000)
        page.evaluate("window.__studio.explode()")
        page.wait_for_timeout(1800)
        capture(page, "burst-menger", "Menger burst", "exploded", 2, 3)

        page.locator("#btnReform").evaluate("(button) => button.click()")
        page.wait_for_function("window.__studio.sim.state === 0", timeout=90000)
        capture(page, "reform-menger", "Menger reformation", "reformed", 2, 0)

        if errors:
            raise RuntimeError("Browser page errors: " + " | ".join(errors[:8]))
        browser.close()
finally:
    server.shutdown()

manifest = {
    "created_at_utc": datetime.now(timezone.utc).isoformat(),
    "revision": os.environ.get("GITHUB_SHA", "local"),
    "renderer": "Chromium + SwiftShader (software GL)",
    "capture_target": "#c",
    "capture_kind": "webgl-canvas-only",
    "note": "PNG captures isolate the WebGL canvas; overlapping DOM siblings are hidden during capture. In-canvas drawing remains. FPS is not a real-GPU benchmark.",
    "scenes": records,
    "browser_errors": errors,
}
with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

if len(records) != 6:
    raise SystemExit(f"Expected 6 reference scenes, captured {len(records)}")
print(f"PASSED: captured {len(records)} WebGL-canvas visual references in {OUT}")
