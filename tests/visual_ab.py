#!/usr/bin/env python3
"""Compare two deterministic Voxel Studio visual benchmark captures.

Usage:
  python tests/visual_ab.py --before path/to/baseline --after path/to/candidate --out artifacts/visual-ab

Requires Pillow. Metrics are diagnostic only; they do not score artistic quality.
"""
import argparse
import html
import json
import sys
from pathlib import Path
from PIL import Image, ImageChops, ImageEnhance, ImageStat

EXPECTED = {"math-surface.png", "fractal-menger.png", "living-coral.png",
            "curve-trefoil.png", "burst-menger.png", "reform-menger.png"}


def load_manifest(folder):
    path = folder / "manifest.json"
    if not path.is_file():
        raise ValueError(f"Missing manifest: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    indexed = {}
    for scene in data.get("scenes", []):
        filename = scene.get("file")
        if not filename or filename in indexed or filename not in EXPECTED:
            raise ValueError(f"Missing, duplicate or unexpected scene in {path}: {filename}")
        indexed[filename] = scene
    if set(indexed) != EXPECTED:
        raise ValueError(f"{path} must contain all six reference scenes")
    if data.get("browser_errors"):
        raise ValueError(f"Browser errors present in {path}")
    return data, indexed


def compare_images(before_path, after_path, out_dir, threshold):
    with Image.open(before_path) as im:
        before = im.convert("RGB")
    with Image.open(after_path) as im:
        after = im.convert("RGB")
    if before.size != after.size:
        raise ValueError(f"Image dimensions differ for {before_path.name}: {before.size} vs {after.size}")
    diff = ImageChops.difference(before, after)
    mean_difference = sum(ImageStat.Stat(diff).mean) / 3.0
    changed = diff.convert("L").point(lambda value: 255 if value > threshold else 0)
    changed_pixels = changed.histogram()[255]
    total_pixels = before.width * before.height
    stem = before_path.stem

    pair = Image.new("RGB", (before.width * 2, before.height))
    pair.paste(before, (0, 0))
    pair.paste(after, (before.width, 0))
    pair.save(out_dir / f"{stem}-ab.png", optimize=True)
    ImageEnhance.Contrast(diff).enhance(4.0).save(out_dir / f"{stem}-diff.png", optimize=True)

    return {
        "filename": before_path.name, "width": before.width, "height": before.height,
        "mean_absolute_difference": round(mean_difference, 4),
        "changed_pixels": changed_pixels, "total_pixels": total_pixels,
        "changed_pixel_ratio": round(changed_pixels / total_pixels, 6),
        "threshold": threshold, "ab_image": f"{stem}-ab.png", "diff_image": f"{stem}-diff.png",
    }


def build_report(before_dir, after_dir, out_dir, threshold):
    before_manifest, before_scenes = load_manifest(before_dir)
    after_manifest, after_scenes = load_manifest(after_dir)
    if before_manifest.get("renderer") != after_manifest.get("renderer"):
        raise ValueError("Renderer mismatch; refusing an invalid A/B comparison")
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for filename in sorted(EXPECTED):
        a, b = before_scenes[filename], after_scenes[filename]
        for field in ("scene", "viewport", "dpr", "shape", "simulationState"):
            if a.get(field) != b.get(field):
                raise ValueError(f"Capture mismatch for {filename}: {field} differs")
        pa, pb = before_dir / filename, after_dir / filename
        if not pa.is_file() or not pb.is_file():
            raise ValueError(f"Missing image pair: {filename}")
        expected_size = a.get("viewport")
        if not isinstance(expected_size, list) or len(expected_size) != 2 or not all(isinstance(v, int) and v > 0 for v in expected_size):
            raise ValueError(f"Invalid viewport metadata for {filename}")
        for image_path in (pa, pb):
            try:
                with Image.open(image_path) as image:
                    image.verify()
                with Image.open(image_path) as image:
                    if list(image.size) != expected_size:
                        raise ValueError(f"Image dimensions do not match manifest viewport for {filename}: {image.size} vs {expected_size}")
            except OSError as exc:
                raise ValueError(f"Invalid PNG for {filename}: {exc}") from exc
        results.append(compare_images(pa, pb, out_dir, threshold))

    payload = {
        "before_revision": before_manifest.get("revision", "unknown"),
        "after_revision": after_manifest.get("revision", "unknown"),
        "renderer": before_manifest.get("renderer", "unknown"),
        "threshold": threshold, "scenes": results,
        "interpretation": "Pixel metrics locate visual changes; they do not determine whether a change is an improvement. Review each A/B pair and diff image.",
    }
    (out_dir / "ab-manifest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    cards = []
    for item in results:
        cards.append(f"""
        <article class="card"><h2>{html.escape(item['filename'])}</h2>
        <p>Mean absolute RGB difference: <b>{item['mean_absolute_difference']}</b>
        · Changed pixels: <b>{item['changed_pixel_ratio'] * 100:.2f}%</b>
        ({item['changed_pixels']:,}/{item['total_pixels']:,}; threshold {threshold})</p>
        <div class="images">
        <figure><img src="{html.escape(item['ab_image'])}" alt="Before on left, after on right"><figcaption>Before ← | → After</figcaption></figure>
        <figure><img src="{html.escape(item['diff_image'])}" alt="Amplified pixel difference"><figcaption>Amplified raw difference</figcaption></figure>
        </div></article>""")
    document = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>Voxel Studio — A/B Visual Comparison</title>
    <style>
    :root{{color-scheme:dark;background:#111318;color:#f1f0ed;font:15px/1.5 system-ui,sans-serif}}
    body{{margin:0;padding:28px;max-width:1500px;margin-inline:auto}}
    header{{border-bottom:1px solid #454955;padding-bottom:18px;margin-bottom:22px}}
    h1{{font-size:clamp(26px,4vw,40px);margin:0 0 8px}} .meta{{color:#b9bec8;display:flex;gap:10px 24px;flex-wrap:wrap}}
    .note{{color:#d7c9a8;max-width:950px}} .card{{background:#1b1f27;border:1px solid #343a46;border-radius:12px;padding:16px;margin:18px 0}}
    h2{{font-size:19px;margin:0 0 8px}} .images{{display:grid;grid-template-columns:2fr 1fr;gap:14px}}
    figure{{margin:0}} img{{display:block;width:100%;height:auto;background:#090a0d;border:1px solid #343a46}}
    figcaption{{color:#aeb5c1;font-size:13px;margin-top:5px}}
    @media(max-width:760px){{.images{{grid-template-columns:1fr}}}}
    </style></head><body><header><h1>Visual A/B Comparator</h1>
    <div class="meta"><span>Before: {html.escape(str(payload['before_revision']))}</span>
    <span>After: {html.escape(str(payload['after_revision']))}</span>
    <span>Renderer: {html.escape(str(payload['renderer']))}</span></div>
    <p class="note">{html.escape(payload['interpretation'])}</p></header>
    <main>{''.join(cards)}</main></body></html>"""
    (out_dir / "index.html").write_text(document, encoding="utf-8")
    print(f"VISUAL A/B: compared {len(results)} matched scenes")
    print(f"HTML REPORT: {out_dir / 'index.html'}")
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", required=True, type=Path)
    parser.add_argument("--after", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--threshold", type=int, default=8)
    args = parser.parse_args()
    if not 0 <= args.threshold <= 255:
        parser.error("--threshold must be between 0 and 255")
    try:
        build_report(args.before, args.after, args.out, args.threshold)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
