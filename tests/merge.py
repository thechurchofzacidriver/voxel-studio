#!/usr/bin/env python3
"""Baseline contract for the game/studio merge.

Usage:
  python tests/merge.py [index.html] [coral-studio.html] [sw.js]

This intentionally records the pre-merge integration boundary. It does not
assert the future architecture (one canvas/context); it protects the current
entry points and persistence data until migration tests replace these checks.
"""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys


class Inventory(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.canvases = []
        self.scripts = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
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

    game = read(game_path)
    coral = read(coral_path)
    sw = read(sw_path)

    game_inv, coral_inv = Inventory(), Inventory()
    game_inv.feed(game)
    coral_inv.feed(coral)

    # Current public entry points and render surfaces.
    check("c" in game_inv.canvases, "game canvas #c remains present", failures)
    check("fx" in game_inv.canvases, "game 2D effects canvas #fx remains present", failures)
    check("gl" in coral_inv.canvases, "Coral canvas #gl remains present before migration", failures)
    check("sim" in game_inv.scripts, "game simulation script #sim remains discoverable", failures)
    check("shapes" in game_inv.scripts, "game shape generator script #shapes remains discoverable", failures)

    # Existing storage keys are migration inputs, not disposable implementation details.
    for key in ("voxel-found", "voxel-theme", "voxel-story", "voxel-lowq"):
        check(key in game, f"legacy game storage key is accounted for: {key}", failures)
    check("coral-studio-merged-v1" in coral,
          "legacy Coral storage key is accounted for", failures)

    # Current render scheduling and graphics ownership are explicitly inventoried.
    game_raf = len(re.findall(r"requestAnimationFrame\\s*\\(", game))
    coral_raf = len(re.findall(r"requestAnimationFrame\\s*\\(", coral))
    check(game_raf >= 1, "game currently owns a scheduled animation frame", failures)
    check(coral_raf >= 1, "Coral currently owns a scheduled animation frame", failures)
    check(bool(re.search(r"getContext\\s*\\(\\s*['\"]webgl2['\"]", game)),
          "game WebGL2 context creation remains identifiable", failures)
    check(bool(re.search(r"getContext\\s*\\(\\s*['\"]webgl2['\"]", coral)),
          "Coral WebGL2 context creation remains identifiable", failures)

    # The service worker must continue to exist and define a shell cache.
    check(bool(re.search(r"const\\s+SHELL\\s*=", sw)),
          "service worker shell asset list remains identifiable", failures)
    check("addAll(SHELL)" in sw, "service worker still precaches its shell list", failures)

    if failures:
        print(f"\\n{len(failures)} baseline contract check(s) failed.")
        return 1
    print("\\nAll baseline merge-contract checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
