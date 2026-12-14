#!/usr/bin/env python3
"""PNG export of the coral mode must frame the same view as the screen, paused or not."""
import base64, io, pathlib, sys
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

root = pathlib.Path(__file__).resolve().parents[1]
ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
failed = 0

with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    pg = b.new_page(viewport={'width': 900, 'height': 600}, accept_downloads=True)
    pg.goto((root / 'coral-studio.html').as_uri())
    pg.wait_for_selector('#loader.done', state='attached', timeout=120000)
    pg.evaluate("document.querySelector('button[data-mode=\"4\"]').click()")
    pg.wait_for_timeout(6000)
    for state in ('paused', 'running'):
        pg.evaluate("document.querySelector('#btnPause').click()")
        pg.wait_for_timeout(1500)
        screen = pg.evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(document.querySelector('canvas').toDataURL()))))")
        with pg.expect_download(timeout=180000) as d:
            pg.evaluate("document.querySelector('#btnExport').click()")
        out = Image.open(d.value.path()).convert('RGB')
        ref = Image.open(io.BytesIO(base64.b64decode(screen.split(',')[1]))).convert('RGB')
        diff = ImageStat.Stat(ImageChops.difference(out.resize((225, 150)), ref.resize((225, 150)))).mean
        ok = sum(diff) / 3 < 8 and out.width > ref.width
        failed += not ok
        print('PASSED' if ok else 'FAILED', state, out.size, ref.size, round(sum(diff) / 3, 2))
    b.close()
sys.exit(bool(failed))
