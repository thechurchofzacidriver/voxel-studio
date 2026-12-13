#!/usr/bin/env python3
"""Measure coarse foreground silhouette diagnostics on WebGL-canvas captures.

Input PNGs must be canvas-only captures produced by visual_benchmark.py.
Metrics are descriptive image statistics, not artistic-quality scores.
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
    px = image.convert("RGB").load()
    samples = []
    step_x = max(1, width // 160)
    step_y = max(1, height // 100)
    for x in range(0, width, step_x):
        samples.extend((px[x, 0], px[x, height - 1]))
    for y in range(0, height, step_y):
        samples.extend((px[0, y], px[width - 1, y]))
    return tuple(sorted(p[c] for p in samples)[len(samples) // 2] for c in range(3))


def measure(path, threshold):
    with Image.open(path) as source:
        image = source.convert("RGB")
    width, height = image.size
    bg = border_median(image)
    pixels = image.load()
    min_x, min_y, max_x, max_y = width, height, -1, -1
    count = 0
    row_counts = [0] * height
    col_counts = [0] * width
    transitions = 0

    for y in range(height):
        previous_active = False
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
                transitions += active != previous_active
            previous_active = active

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
        "interpretation": "descriptive only; inspect the canvas image before drawing artistic conclusions",
    }


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("artifacts/visual")
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"Missing visual manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("capture_target") != "#c" or manifest.get("capture_kind") != "webgl-canvas-only":
        raise SystemExit("Silhouette analysis requires WebGL-canvas-only captures; page screenshots are not accepted")
    scenes = manifest.get("scenes", [])
    files = [scene.get("file") for scene in scenes]
    if len(files) != len(set(files)) or set(files) != EXPECTED:
        raise SystemExit(f"Manifest scene set mismatch: missing={sorted(EXPECTED-set(files))}, extra={sorted(set(files)-EXPECTED)}")
    results = []
    for scene in scenes:
        filename = scene["file"]
        if scene.get("captureTarget") != "#c" or scene.get("captureKind") != "webgl-canvas-only":
            raise SystemExit(f"Scene is not a canvas-only capture: {filename}")
        path = root / filename
        if not path.is_file():
            raise SystemExit(f"Missing capture: {path}")
        with Image.open(path) as image:
            actual_size = list(image.size)
        if actual_size != scene.get("viewport"):
            raise SystemExit(f"Canvas PNG dimensions do not match manifest for {filename}: {actual_size} vs {scene.get('viewport')}")
        result = analyze(path)
        if result["width"] < 2 or result["height"] < 2:
            raise SystemExit(f"Invalid capture dimensions: {filename}")
        if all(row["foreground_pixels"] == 0 for row in result["threshold_sweep"]):
            raise SystemExit(f"No foreground detected at any threshold: {filename}")
        results.append(result)
    output = {
        "method": "canvas-only border-median RGB distance threshold sweep",
        "capture_target": "#c",
        "capture_kind": "webgl-canvas-only",
        "scenes": results,
    }
    destination = root / "silhouette-metrics.json"
    destination.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"SILHOUETTE OBSERVATORY: measured {len(results)} canvas-only scenes -> {destination}")


if __name__ == "__main__":
    main()
