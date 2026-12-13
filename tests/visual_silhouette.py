#!/usr/bin/env python3
"""Measure coarse foreground silhouette diagnostics for the six visual captures.

These are descriptive image statistics, not artistic-quality scores. The
background reference is estimated from the image border; thresholds are
reported as a sweep to expose sensitivity to glow and dark backgrounds.
"""
import json
import sys
from pathlib import Path
from PIL import Image

EXPECTED = {
    "math-surface.png", "fractal-menger.png", "living-coral.png",
    "curve-trefoil.png", "burst-menger.png", "reform-menger.png",
}
THRESHOLDS = (18, 28, 42)


def border_median(image):
    width, height = image.size
    rgb = image.convert("RGB")
    px = rgb.load()
    samples = []
    step_x = max(1, width // 160)
    step_y = max(1, height // 100)
    for x in range(0, width, step_x):
        samples.append(px[x, 0])
        samples.append(px[x, height - 1])
    for y in range(0, height, step_y):
        samples.append(px[0, y])
        samples.append(px[width - 1, y])
    channels = []
    for channel in range(3):
        values = sorted(p[channel] for p in samples)
        channels.append(values[len(values) // 2])
    return tuple(channels)


def measure(path, threshold):
    image = Image.open(path).convert("RGB")
    width, height = image.size
    bg = border_median(image)
    pixels = image.load()
    min_x, min_y, max_x, max_y = width, height, -1, -1
    count = 0
    row_counts = [0] * height
    col_counts = [0] * width
    transitions = 0
    previous = None
    for y in range(height):
        for x in range(width):
            p = pixels[x, y]
            active = sum((p[c] - bg[c]) ** 2 for c in range(3)) >= threshold ** 2
            if active:
                count += 1
                row_counts[y] += 1
                col_counts[x] += 1
                min_x, min_y = min(min_x, x), min(min_y, y)
                max_x, max_y = max(max_x, x), max(max_y, y)
            if x:
                left = pixels[x - 1, y]
                left_active = sum((left[c] - bg[c]) ** 2 for c in range(3)) >= threshold ** 2
                transitions += active != left_active
    if count:
        bbox = [min_x, min_y, max_x + 1, max_y + 1]
        bw, bh = max_x - min_x + 1, max_y - min_y + 1
        occupied_rows = sum(v > 0 for v in row_counts)
        occupied_cols = sum(v > 0 for v in col_counts)
    else:
        bbox, bw, bh, occupied_rows, occupied_cols = None, 0, 0, 0, 0
    return {
        "threshold_rgb_distance": threshold,
        "background_rgb_median": list(bg),
        "foreground_pixels": count,
        "foreground_ratio": round(count / (width * height), 6),
        "bbox_xyxy": bbox,
        "bbox_width_ratio": round(bw / width, 6),
        "bbox_height_ratio": round(bh / height, 6),
        "occupied_row_ratio": round(occupied_rows / height, 6),
        "occupied_column_ratio": round(occupied_cols / width, 6),
        "horizontal_edge_transitions_per_pixel": round(transitions / (width * height), 6),
    }


def analyze(path):
    with Image.open(path) as image:
        width, height = image.size
    return {
        "file": path.name,
        "width": width,
        "height": height,
        "threshold_sweep": [measure(path, t) for t in THRESHOLDS],
        "interpretation": "descriptive only; inspect the image before drawing artistic conclusions",
    }


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("artifacts/visual")
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"Missing visual manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    files = {scene.get("file") for scene in manifest.get("scenes", [])}
    if files != EXPECTED:
        raise SystemExit(f"Manifest scene set mismatch: missing={sorted(EXPECTED-files)}, extra={sorted(files-EXPECTED)}")
    results = []
    for filename in sorted(EXPECTED):
        path = root / filename
        if not path.is_file():
            raise SystemExit(f"Missing capture: {path}")
        result = analyze(path)
        if result["width"] < 2 or result["height"] < 2:
            raise SystemExit(f"Invalid capture dimensions: {filename}")
        if all(row["foreground_pixels"] == 0 for row in result["threshold_sweep"]):
            raise SystemExit(f"No foreground detected at any threshold: {filename}")
        results.append(result)
    output = {"method": "border-median RGB distance threshold sweep", "scenes": results}
    destination = root / "silhouette-metrics.json"
    destination.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SILHOUETTE OBSERVATORY: measured {len(results)} scenes -> {destination}")


if __name__ == "__main__":
    main()
