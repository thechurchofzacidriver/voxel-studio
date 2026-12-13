#!/usr/bin/env python3
"""Synthetic contract test for silhouette diagnostics."""
import json
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw
from visual_silhouette import analyze


def main():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "synthetic.png"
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
    print("PASSED: silhouette diagnostics synthetic contract")


if __name__ == "__main__":
    main()
