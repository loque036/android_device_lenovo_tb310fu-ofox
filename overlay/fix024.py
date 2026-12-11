#!/usr/bin/env python3
# fix024: OrangeFox theme fixes from the run16 user test
#
# 1. Fonts page could not be left (back arrow and gestures dead): fix018 removed the "Inter Display"
#    list items, so OrangeFox's own size reduction (delete each font3..font9 line plus the next 2) ate
#    a </listbox>, customization.xml no longer parsed and the font sub-pages were lost. fix018 now
#    keeps those items, and tb310fu-ofox-build.sh parses every theme XML in the final ramdisk.
# 2. The back gesture from the right edge did not work, from the left it did. The edge zones are only
#    48 theme px wide (35 screen px here); the right zone is widened to 72 (53 px), the left one too so
#    both sides behave the same.
import sys

TAG = "(024):"
NAV = "/src/bootable/recovery/gui/theme/portrait_hdpi/pages/templates/navbar.xml"


def fail(msg):
    print(f"!!! PATCH FAILED: {TAG} {msg}")
    sys.exit(1)


try:
    s = open(NAV).read()
except OSError as e:
    fail(str(e))

pairs = [('<placement x="1032" y="%ab_h%" w="48" ', '<placement x="1008" y="%ab_h%" w="72" '),
         ('<placement x="0" y="%ab_h%" w="48" ', '<placement x="0" y="%ab_h%" w="72" ')]
changed = []
for old, new in pairs:
    if old in s:
        if s.count(old) != 2:
            fail(f"expected 2 matches of {old!r}, found {s.count(old)}")
        s = s.replace(old, new)
        changed.append(new.split('"')[1] + "/72")
    elif s.count(new) != 2:
        fail(f"neither old nor new edge zone found: {new!r}")
if not changed:
    print(f"{TAG} already")
    sys.exit(0)
open(NAV, "w").write(s)
print(f"{TAG} back gesture edge zones 72 wide ({', '.join(changed)})")
