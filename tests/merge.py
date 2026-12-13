#!/usr/bin/env python3
"""Baseline contract for the game/studio merge.

Usage:
  python tests/merge.py [index.html] [coral-studio.html] [sw.js]

This records the pre-merge integration boundary. It does not impose the future
one-canvas architecture; it protects current entry points and persistence data
until migration tests replace these checks.
"""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys


class Inventory(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canvases = []
        self.scripts = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "canvas":
            self.canvases.append(attrs.get("id"))
        if tag == "script" and attrs.get("id"):
            self.scripts.add(attrs["id"])


def read(path):
    p = Path(path)
    if not p.is_file():
        raise AssertionError(f"required file is missing: {p}")
    return p.read_text(encoding="utf-8")


def check(condition, message, failures):
    print(("PASSED " if condition else "FAILED ") + message)
    if not condition:
        failures.append(message)


def main():
    game_path = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    coral_path = sys.argv[2] if len(sys.argv) > 2 else "coral-studio.html"
    sw_path = sys.argv[3] if len(sys.argv) > 3 else "sw.js"
    failures = []

    game, coral, sw = read(game_path), read(coral_path), read(sw_path)
    game_inv, coral_inv = Inventory(), Inventory()
    game_inv.feed(game)
    coral_inv.feed(coral)

    # Current public entry points and render surfaces.
    check("c" in game_inv.canvases, "game canvas #c remains present", failures)
    check("fx" in game_inv.canvases, "game effects canvas #fx remains present", failures)
    check("gl" in coral_inv.canvases, "Coral canvas #gl remains present before migration", failures)
    check("sim" in game_inv.scripts, "game simulation script #sim remains discoverable", failures)
    check("shapes" in game_inv.scripts, "game shape generator #shapes remains discoverable", failures)

    # Existing storage keys are migration inputs, not disposable details.
    for key in ("voxel-found", "voxel-theme", "voxel-story", "voxel-lowq"):
        check(key in game, f"legacy game storage key is accounted for: {key}", failures)
    check("coral-studio-merged-v1" in coral,
          "legacy Coral storage key is accounted for", failures)

    # Current render scheduling and graphics ownership are inventoried.
    game_raf = len(re.findall(r"requestAnimationFrame\s*\(", game))
    coral_raf = len(re.findall(r"requestAnimationFrame\s*\(", coral))
    check(game_raf >= 1, "game currently schedules animation frames", failures)
    check(coral_raf >= 1, "Coral currently schedules animation frames", failures)
    check(bool(re.search(r"getContext\s*\(\s*['\"]webgl2['\"]", game)),
          "game WebGL2 context creation remains identifiable", failures)
    check(bool(re.search(r"getContext\s*\(\s*['\"]webgl2['\"]", coral)),
          "Coral WebGL2 context creation remains identifiable", failures)

    # Stage 1 lifecycle scaffold is loaded without replacing either engine.
    manager_path = Path("mode-manager.js")
    check(manager_path.is_file(), "mode manager scaffold exists", failures)
    check('src="mode-manager.js"' in game,
          "game entry loads the mode manager before its runtime", failures)
    manager = manager_path.read_text(encoding="utf-8") if manager_path.is_file() else ""
    for symbol in ("class ModeManager", "class StudioHost", "switchTo(target", "async suspend"):
        check(symbol in manager, f"mode manager lifecycle contract exists: {symbol}", failures)

    # The service worker must continue to define and precache its shell.
    check(bool(re.search(r"\bSHELL\s*=", sw)),
          "service worker shell asset list remains identifiable", failures)
    check("addAll(SHELL)" in sw, "service worker still precaches its shell list", failures)

    if failures:
        print(f"\n{len(failures)} baseline contract check(s) failed.")
        return 1
    print("\nAll baseline merge-contract checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
