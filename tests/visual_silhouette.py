#!/usr/bin/env python3
"""Measure foreground silhouette diagnostics against a spatial edge-background model.

Canvas captures may contain gradients and in-canvas controls. Metrics remain descriptive.
"""
import json
import sys
from pathlib import Path
from PIL import Image, ImageChops

EXPECTED = {"math-surface.png", "fractal-menger.png", "living-coral.png",
            "curve-trefoil.png", "burst-menger.png", "reform-menger.png"}
THRESHOLDS = (18, 28, 42)
CORNER_FRACTION = 0.08


def median_color(image, box):
    crop = image.crop(box).resize((max(1, min(64, box[2]-box[0])), max(1, min(64, box[3]-box[1]))))
    hist = crop.histogram()
    total = crop.width * crop.height
    result = []
    for channel in range(3):
        counts = hist[channel * 256:(channel + 1) * 256]
        acc = 0
        for value, count in enumerate(counts):
            acc += count
            if acc >= (total + 1) // 2:
                result.append(value)
                break
    return tuple(result)


def background_field(image):
    width, height = image.size
    dx, dy = max(2, int(width * CORNER_FRACTION)), max(2, int(height * CORNER_FRACTION))
    corners = [
        median_color(image, (0, 0, dx, dy)),
        median_color(image, (width-dx, 0, width, dy)),
        median_color(image, (0, height-dy, dx, height)),
        median_color(image, (width-dx, height-dy, width, height)),
    ]
    # A 2x2 corner field resized bilinearly models smooth background gradients.
    field = Image.new("RGB", (2, 2))
    field.putpixel((0, 0), corners[0]); field.putpixel((1, 0), corners[1])
    field.putpixel((0, 1), corners[2]); field.putpixel((1, 1), corners[3])
    field = field.resize((width, height), Image.Resampling.BILINEAR)
    channels = ImageChops.difference(image, field).split()
    distance = ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2])
    return distance, corners


def measure(path, threshold):
    with Image.open(path) as source:
        image = source.convert("RGB")
    width, height = image.size
    distances, corners = background_field(image)
    distance_pixels = distances.load()
    min_x, min_y, max_x, max_y = width, height, -1, -1
    count = 0
    row_counts, col_counts = [0]*height, [0]*width
    transitions = 0
    for y in range(height):
        previous = False
        for x in range(width):
            distance = distance_pixels[x, y]
            active = distance >= threshold
            if active:
                count += 1; row_counts[y] += 1; col_counts[x] += 1
                min_x, min_y = min(min_x, x), min(min_y, y)
                max_x, max_y = max(max_x, x), max(max_y, y)
            if x:
                transitions += active != previous
            previous = active
    if count:
        bbox = [min_x, min_y, max_x+1, max_y+1]
        bw, bh = max_x-min_x+1, max_y-min_y+1
        occupied_rows, occupied_cols = sum(v > 0 for v in row_counts), sum(v > 0 for v in col_counts)
    else:
        bbox, bw, bh, occupied_rows, occupied_cols = None, 0, 0, 0, 0
    return {
        "threshold_max_channel_rgb_distance": threshold,
        "background_model": "bilinear interpolation of four robust corner medians",
        "background_corner_rgb_medians": [list(c) for c in corners],
        "foreground_pixels": count,
        "foreground_ratio": round(count/(width*height), 6),
        "bbox_xyxy": bbox,
        "bbox_width_ratio": round(bw/width, 6),
        "bbox_height_ratio": round(bh/height, 6),
        "occupied_row_ratio": round(occupied_rows/height, 6),
        "occupied_column_ratio": round(occupied_cols/width, 6),
        "horizontal_edge_transitions_per_pixel": round(transitions/(width*height), 6),
    }


def analyze(path):
    with Image.open(path) as image:
        width, height = image.size
    return {"file": path.name, "width": width, "height": height,
            "threshold_sweep": [measure(path, t) for t in THRESHOLDS],
            "interpretation": "descriptive candidate mask; inspect source image; not an artistic-quality score"}


def main():
    root = Path(sys.argv[1]) if len(sys.argv)>1 else Path("artifacts/visual")
    manifest = json.loads((root/"manifest.json").read_text(encoding="utf-8"))
    if manifest.get("capture_target") != "#c" or manifest.get("capture_kind") != "webgl-canvas-only":
        raise SystemExit("Silhouette analysis requires WebGL-canvas-only captures")
    scenes = manifest.get("scenes", [])
    files = [s.get("file") for s in scenes]
    if len(files) != len(set(files)) or set(files) != EXPECTED:
        raise SystemExit("Manifest must contain each of the six expected scenes exactly once")
    results=[]
    for scene in scenes:
        filename=scene["file"]
        if scene.get("captureTarget") != "#c" or scene.get("captureKind") != "webgl-canvas-only":
            raise SystemExit(f"Scene is not a canvas-only capture: {filename}")
        path=root/filename
        with Image.open(path) as im:
            if list(im.size) != scene.get("viewport"):
                raise SystemExit(f"Image dimensions do not match manifest for {filename}")
        results.append(analyze(path))
    output={"method":"bilinear corner-median background model with maximum-channel RGB-distance threshold sweep",
            "capture_target":"#c", "capture_kind":"webgl-canvas-only",
            "limitations":["in-canvas controls and labels remain part of the captured image",
                           "complex non-bilinear backgrounds and broad lighting halos may still be classified as foreground",
                           "metrics are descriptive and require human review"], "scenes":results}
    (root/"silhouette-metrics.json").write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"SILHOUETTE OBSERVATORY: measured {len(results)} scenes")

if __name__=="__main__": main()
