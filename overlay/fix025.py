#!/usr/bin/env python3
# fix025: OrangeFox code that mixes screen pixels and theme units (shown by the fix023 scale)
#
# 1. Lock screen could not be unlocked (user, run20) and the swipe-up home gesture was dead:
#    gesture.cpp compares the touch y (screen pixels) with center_y = OF_SCREEN_H / 2 (theme units).
#    On a 1080 px wide phone both are the same; here OF_SCREEN_H 2412 gives 1206, the swipe must
#    start below about 1118 px and end above 1206 px, which is impossible. center_y is now scaled.
# 2. Battery icon showed a second half battery to its right: the icon image keeps its aspect
#    (scaled by min(width, height) = 0.556), but the level fill, the charging bolt position and the
#    text padding were scaled by the width (0.74), so the fill ran past the outline. They now use the
#    same scale as the image.
import sys

TAG = "(025):"
GUI = "/src/bootable/recovery/gui"
DECL = 'extern "C" int scale_theme_y(int initial_y);  // fix025\nextern "C" int scale_theme_min(int initial_value);  // fix025\n'
ANCHOR = "#include <sys/types.h>\n"


def fail(msg):
    print(f"!!! PATCH FAILED: {TAG} {msg}")
    sys.exit(1)


EDITS = {
    "gesture.cpp": [('int center = DataManager::GetIntValue("center_y");',
                     'int center = scale_theme_y(DataManager::GetIntValue("center_y")); // fix025: theme units -> pixels')],
    "battery.cpp": [('mDX = LoadAttrIntScaleX(child, "dx", 0);', 'mDX = scale_theme_min(LoadAttrInt(child, "dx", 0)); // fix025'),
                    ('mDY = LoadAttrIntScaleY(child, "dy", 0);', 'mDY = scale_theme_min(LoadAttrInt(child, "dy", 0)); // fix025'),
                    ('mDW = LoadAttrIntScaleX(child, "dw", 32);', 'mDW = scale_theme_min(LoadAttrInt(child, "dw", 32)); // fix025'),
                    ('mDH = LoadAttrIntScaleY(child, "dh", 18);', 'mDH = scale_theme_min(LoadAttrInt(child, "dh", 18)); // fix025'),
                    ('mCX = LoadAttrIntScaleX(child, "x", 0);', 'mCX = scale_theme_min(LoadAttrInt(child, "x", 0)); // fix025'),
                    ('mCY = LoadAttrIntScaleY(child, "y", 0);', 'mCY = scale_theme_min(LoadAttrInt(child, "y", 0)); // fix025'),
                    ('mPadding = LoadAttrIntScaleX(FindNode(node, "font"), "padding", 0);',
                     'mPadding = scale_theme_min(LoadAttrInt(FindNode(node, "font"), "padding", 0)); // fix025')],
}
changed = []
for fn, pairs in EDITS.items():
    p = f"{GUI}/{fn}"
    try:
        s = open(p).read()
    except OSError as e:
        fail(str(e))
    n = s
    for old, new in pairs:
        if new in n:
            continue
        if n.count(old) != 1:
            fail(f"{fn}: expected 1 match of {old!r}, found {n.count(old)}")
        n = n.replace(old, new)
    if DECL not in n:
        if n.count(ANCHOR) < 1:
            fail(f"{fn}: include anchor not found")
        n = n.replace(ANCHOR, ANCHOR + DECL, 1)
    if n != s:
        open(p, "w").write(n)
        changed.append(fn)
print(f"{TAG} " + (", ".join(changed) if changed else "already"))
