#!/usr/bin/env python3
"""Synthetic contract tests for canvas-only silhouette diagnostics."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from visual_silhouette import analyze

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tests" / "visual_silhouette.py"
SCENES = [
    "math-surface.png", "fractal-menger.png", "living-coral.png",
    "curve-trefoil.png", "burst-menger.png", "reform-menger.png",
]


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        path = root / "synthetic.png"
        image = Image.new("RGB", (100, 80), (8, 10, 20))
        draw = ImageDraw.Draw(image)
        draw.rectangle((30, 20, 69, 59), fill=(240, 230, 220))
        image.save(path)
        result = analyze(path)
        assert result["width"] == 100 and result["height"] == 80
        low, medium, high = result["threshold_sweep"]
        assert low["foreground_pixels"] >= medium["foreground_pixels"] >= high["foreground_pixels"]
        assert medium["bbox_xyxy"] == [30, 20, 70, 60]
        assert 0 < medium["foreground_ratio"] < 1
        assert medium["bbox_width_ratio"] == 0.4
        assert medium["bbox_height_ratio"] == 0.5

        # Reject legacy full-page screenshots even when all six files exist.
        legacy = root / "legacy"
        legacy.mkdir()
        records = []
        for filename in SCENES:
            Image.new("RGB", (100, 80), (8, 10, 20)).save(legacy / filename)
            records.append({"file": filename, "viewport": [100, 80]})
        (legacy / "manifest.json").write_text(json.dumps({"scenes": records}), encoding="utf-8")
        rejected = subprocess.run(
            [sys.executable, str(SCRIPT), str(legacy)],
            capture_output=True, text=True,
        )
        assert rejected.returncode != 0
        assert "WebGL-canvas-only" in rejected.stderr
    print("PASSED: canvas-only silhouette synthetic contract")


if __name__ == "__main__":
    main()
