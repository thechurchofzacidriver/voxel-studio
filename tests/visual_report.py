#!/usr/bin/env python3
"""Build a self-contained HTML index for a visual benchmark artifact.

The report validates that every manifest scene has a real PNG capture and
records image dimensions and SHA-256 hashes. It does not score artistic quality.
"""
import hashlib
import html
import json
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "artifacts" / "visual"
MANIFEST = ARTIFACT_DIR / "manifest.json"
REPORT = ARTIFACT_DIR / "index.html"
EXPECTED_SCENES = {
    "math-surface.png",
    "fractal-menger.png",
    "klein-surface.png",
    "curve-trefoil.png",
    "burst-menger.png",
    "reform-menger.png",
}


def png_dimensions(path):
    with path.open("rb") as stream:
        header = stream.read(24)
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"Not a valid PNG capture: {path.name}")
    return struct.unpack(">II", header[16:24])


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    if not MANIFEST.is_file():
        raise SystemExit(f"Missing visual manifest: {MANIFEST}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    scenes = manifest.get("scenes", [])
    if len(scenes) != 6:
        raise SystemExit(f"Expected 6 scenes in manifest, found {len(scenes)}")
    if manifest.get("browser_errors"):
        raise SystemExit("Browser errors are present; refusing to publish a clean visual report")

    seen = set()
    cards = []
    for scene in scenes:
        filename = scene.get("file")
        if filename in seen:
            raise SystemExit(f"Duplicate scene image in manifest: {filename}")
        seen.add(filename)
        if filename not in EXPECTED_SCENES:
            raise SystemExit(f"Unexpected scene image in manifest: {filename}")
        path = ARTIFACT_DIR / filename
        if not path.is_file() or path.stat().st_size == 0:
            raise SystemExit(f"Missing or empty scene image: {path}")
        width, height = png_dimensions(path)
        if (width, height) != tuple(scene.get("viewport", [])):
            raise SystemExit(
                f"Viewport/image mismatch for {filename}: manifest={scene.get('viewport')}, png={(width, height)}"
            )
        cards.append({
            "label": scene.get("label", filename),
            "scene": scene.get("scene", "unknown"),
            "filename": filename,
            "width": width,
            "height": height,
            "bytes": path.stat().st_size,
            "sha": sha256(path),
            "shape": scene.get("shapeName", scene.get("shape", "unknown")),
            "particles": scene.get("particleCount", "unknown"),
            "state": scene.get("simulationState", "unknown"),
            "fps": scene.get("fpsEstimate", "unknown"),
            "webgl": scene.get("webglError", "unknown"),
        })

    if seen != EXPECTED_SCENES:
        missing = sorted(EXPECTED_SCENES - seen)
        raise SystemExit(f"Manifest is missing expected captures: {', '.join(missing)}")

    cards_html = []
    for card in cards:
        cards_html.append(f"""
        <article class="card">
          <a href="{html.escape(card['filename'])}"><img src="{html.escape(card['filename'])}" alt="{html.escape(str(card['label']))}"></a>
          <div class="body">
            <h2>{html.escape(str(card['label']))}</h2>
            <p>{html.escape(str(card['scene']))} · {html.escape(str(card['shape']))}</p>
            <dl>
              <dt>Viewport</dt><dd>{card['width']} × {card['height']}</dd>
              <dt>Particles</dt><dd>{html.escape(str(card['particles']))}</dd>
              <dt>Simulation state</dt><dd>{html.escape(str(card['state']))}</dd>
              <dt>FPS estimate</dt><dd>{html.escape(str(card['fps']))}</dd>
              <dt>WebGL error</dt><dd>{html.escape(str(card['webgl']))}</dd>
              <dt>File size</dt><dd>{card['bytes']:,} bytes</dd>
            </dl>
            <details><summary>SHA-256</summary><code>{card['sha']}</code></details>
          </div>
        </article>""")

    renderer = html.escape(str(manifest.get("renderer", "unknown")))
    revision = html.escape(str(manifest.get("revision", "unknown")))
    created = html.escape(str(manifest.get("created_at_utc", "unknown")))
    note = html.escape(str(manifest.get("note", "")))
    document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Voxel Studio — Visual Quality Report</title>
<style>
:root{{color-scheme:dark;background:#111318;color:#f1f0ed;font:15px/1.5 system-ui,sans-serif}}
body{{margin:0;padding:32px;max-width:1440px;margin-inline:auto}}
header{{border-bottom:1px solid #454955;padding-bottom:20px;margin-bottom:24px}}
h1{{font-size:clamp(28px,4vw,44px);margin:0 0 8px}} .meta{{color:#b9bec8;display:flex;gap:10px 24px;flex-wrap:wrap}}
.note{{color:#d7c9a8;max-width:850px}} .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:20px}}
.card{{background:#1b1f27;border:1px solid #343a46;border-radius:14px;overflow:hidden}}
img{{display:block;width:100%;aspect-ratio:16/10;object-fit:contain;background:#090a0d}}
.body{{padding:16px}} h2{{margin:0 0 4px;font-size:20px}} p{{margin:0 0 12px;color:#aeb5c1}}
dl{{display:grid;grid-template-columns:1fr auto;gap:4px 16px;margin:0 0 12px}}dt{{color:#aeb5c1}}dd{{margin:0;text-align:right;font-variant-numeric:tabular-nums}}
summary{{cursor:pointer;color:#b9bec8}} code{{display:block;overflow-wrap:anywhere;font-size:11px;margin-top:8px;color:#c9d5e8}}
footer{{margin-top:28px;color:#9da5b2;font-size:13px}}
</style></head><body>
<header><h1>Visual Quality Observatory</h1>
<div class="meta"><span>Revision: <code>{revision}</code></span><span>Captured: {created}</span><span>Renderer: {renderer}</span></div>
<p class="note">{note}</p></header>
<main class="grid">{''.join(cards_html)}</main>
<footer>Automated integrity report only. Image diffs can reveal regressions, but artistic quality requires human review. Software GL is not a real-GPU performance benchmark.</footer>
</body></html>"""
    REPORT.write_text(document, encoding="utf-8")
    print(f"VISUAL REPORT: validated {len(cards)} PNG captures")
    print(f"REPORT: {REPORT}")


if __name__ == "__main__":
    main()
