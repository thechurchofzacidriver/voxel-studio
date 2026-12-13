#!/usr/bin/env python3
"""Synthetic contract test for visual_ab.py; requires Pillow."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "visual_ab.py"
SCENES = ["math-surface.png", "fractal-menger.png", "living-coral.png",
          "curve-trefoil.png", "burst-menger.png", "reform-menger.png"]


def make_capture(folder, revision, changed=False):
    folder.mkdir()
    records = []
    for index, filename in enumerate(SCENES):
        image = Image.new("RGB", (32, 24), (30 + index * 10, 50, 80))
        if changed and index == 0:
            ImageDraw.Draw(image).rectangle((8, 6, 17, 15), fill=(240, 30, 60))
        image.save(folder / filename)
        records.append({
            "file": filename,
            "scene": "formed" if index < 4 else ("exploded" if index == 4 else "reformed"),
            "viewport": [32, 24], "dpr": 1,
            "shape": index if index < 4 else 2,
            "simulationState": 3 if index == 4 else 0,
        })
    (folder / "manifest.json").write_text(json.dumps({
        "revision": revision, "renderer": "Chromium + SwiftShader (software GL)",
        "browser_errors": [], "scenes": records,
    }), encoding="utf-8")


def main():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        before, after, out = root / "before", root / "after", root / "out"
        make_capture(before, "baseline")
        make_capture(after, "candidate", changed=True)
        subprocess.run([sys.executable, str(SCRIPT), "--before", str(before),
                        "--after", str(after), "--out", str(out)], check=True)
        report = json.loads((out / "ab-manifest.json").read_text(encoding="utf-8"))
        assert len(report["scenes"]) == 6
        changed_scene = next(item for item in report["scenes"] if item["filename"] == "math-surface.png")
        assert changed_scene["changed_pixels"] > 0
        assert all((out / item["ab_image"]).is_file() for item in report["scenes"])
        assert all((out / item["diff_image"]).is_file() for item in report["scenes"])
        assert (out / "index.html").is_file()

        # A mismatched capture must be rejected before producing a misleading comparison.
        bad = root / "bad"
        make_capture(bad, "bad-candidate")
        with Image.new("RGB", (31, 24), (0, 0, 0)) as wrong_size:
            wrong_size.save(bad / SCENES[0])
        rejected = subprocess.run([sys.executable, str(SCRIPT), "--before", str(before),
                                   "--after", str(bad), "--out", str(root / "rejected")],
                                  capture_output=True, text=True)
        assert rejected.returncode != 0
        assert "dimensions do not match manifest viewport" in rejected.stderr
    print("PASSED: visual A/B comparator synthetic contract")


if __name__ == "__main__":
    main()
