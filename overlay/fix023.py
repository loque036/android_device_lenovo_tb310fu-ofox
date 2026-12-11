#!/usr/bin/env python3
# fix023: OrangeFox UI at 75% of the fix020 size on the 800x1340 screen
#
# User (run16): "it still looks very big", asked for 75% of that size.
# OrangeFox's theme is laid out on a fixed 1080 px wide canvas, so the width scale stays 800/1080 = 0.74
# (cards, columns and lists keep using the full screen width). Heights and fonts follow the theme
# height: fonts use min(width scale, height scale), and 47 of the 49 theme images keep their aspect.
# OF_SCREEN_H 2412 (= 1340 / (0.7407 * 0.75)) gives a height scale of 0.556, i.e. text, icons, rows and
# bars at 75% of the fix020 size, with about a third more rows per screen. The status bar height
# (OF_STATUS_H 72) is in the same units and shrinks with it.
import sys

TAG = "(023):"
BC = "/src/device/lenovo/tb310fu/BoardConfig.mk"


def fail(msg):
    print(f"!!! PATCH FAILED: {TAG} {msg}")
    sys.exit(1)


try:
    bc = open(BC).read()
except OSError as e:
    fail(str(e))

OLD, NEW = "OF_SCREEN_H := 1809\n", "OF_SCREEN_H := 2412\n"
if NEW in bc and OLD not in bc:
    print(f"{TAG} already")
    sys.exit(0)
if bc.count(OLD) != 1:
    fail(f"expected 1 match of {OLD.strip()!r}, found {bc.count(OLD)}")
open(BC, "w").write(bc.replace(OLD, NEW))
print(f"{TAG} {NEW.strip()}")
