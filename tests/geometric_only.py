#!/usr/bin/env python3
"""Guard the geometric-only Studio shape catalog."""
from pathlib import Path
import re
import sys

source = Path(sys.argv[1] if len(sys.argv) > 1 else "coral-studio.html").read_text(encoding="utf-8")

mode_cards = re.findall(r'<button class="mode-card[^"]*" data-mode="(\d+)"', source)
assert mode_cards == ["0", "1", "2", "3"], f"Expected four geometric modes, got {mode_cards}"
assert "شاخهٔ مرجانیِ زنده" not in source, "Coral shape must not be exposed in the mode picker"
assert "مرجانِ زنده (مرجع)" not in source, "Coral preset must not be exposed"
assert "S.mode=clamp(Math.round(m)||0,0,3);" in source, "Mode selection must reject legacy mode 4"
assert "S.mode=clamp(Math.round(d.mode),0,3);" in source, "Saved legacy mode 4 must migrate to a geometric mode"
assert len(re.findall(r'<button class="preset" data-p="\d+"', source)) == 5, "Expected five geometric presets"
assert "a.download='voxel-fractal-'+['mandelbulb','menger','mandelbox','lorenz'][S.mode]" in source
print("PASS: Studio exposes geometric modes and presets only; legacy coral mode is clamped.")
