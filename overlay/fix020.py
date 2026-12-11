#!/usr/bin/env python3
# fix020: OrangeFox UI on the TB310FU screen: scaling, battery, brightness, input
#
# Reported by the user on run13 (2026-12-11): battery % and charging status don't show, the UI is
# gigantic and some pages look out of place (text spilling out of the cards on the About page),
# scrolling doesn't work in most menus, brightness doesn't work. Checked on the tablet:
#  1. recovery.log: "Scaling theme width 0.740741x and height 1.000000x". OF_SCREEN_H is the screen
#     height *as if the screen were 1080 px wide* (OrangeFox's theme is 1080 wide). fix005 set the
#     real height (1340), so widths shrank to 800/1080 but heights did not: every element was stretched
#     35% taller than designed. 1340 * 1080 / 800 = 1809 gives one uniform scale (0.7407 both ways).
#     OF_STATUS_H is in the same 1080-wide units: back to OrangeFox's default 72 (fix005 had 48).
#     The scrolling problem is expected to come from the same wrong height; to be retested.
#  2. /sys/class/power_supply/battery/capacity=100 and status=Charging are there, but OrangeFox asks
#     the health HAL, which does not run in this recovery (hwservicemanager: "Tried to start
#     android.hardware.health@2.0::IHealth/default as a lazy service, but was unable to").
#     orangefox.mk itself calls the health path "broken on Mtk": TW_USE_LEGACY_BATTERY_SERVICES := true.
#  3. /sys/class/leds/lcd-backlight/max_brightness is 255, but the tree set TW_MAX_BRIGHTNESS 4050 and
#     TW_DEFAULT_BRIGHTNESS 2045 (recovery.log: "Setting brightness control to 4050"). Writing 60 and
#     200 by hand works. Now 255 / 128.
#  4. Five SAR proximity channels (aw_sar0_ch0..4, the aw9610x sensor) register as key devices.
#     events.cpp now ignores every device whose name starts with "aw_sar", after (and independent of)
#     the TW_INPUT_BLACKLIST handling, whose "\x0a"-separated value is fragile through make/Soong.
import sys

TAG = "(020)"
BC = "/src/device/lenovo/tb310fu/BoardConfig.mk"
EV = "/src/bootable/recovery/minuitwrp/events.cpp"


def fail(msg):
    print(f"!!! PATCH FAILED: {TAG} {msg}")
    sys.exit(1)


changed = []
try:
    bc = open(BC).read()
    ev = open(EV).read()
except OSError as e:
    fail(str(e))

for old, new in (("OF_SCREEN_H := 1340\n", "OF_SCREEN_H := 1809\n"),
                 ("OF_STATUS_H := 48\n", "OF_STATUS_H := 72\n"),
                 ("TW_DEFAULT_BRIGHTNESS := 2045\n", "TW_DEFAULT_BRIGHTNESS := 128\n"),
                 ("TW_MAX_BRIGHTNESS := 4050\n", "TW_MAX_BRIGHTNESS := 255\n")):
    if (new in bc or (new.startswith("OF_SCREEN_H") and "OF_SCREEN_H := 2412\n" in bc)) and old not in bc:  # 2412: fix023
        continue
    if bc.count(old) != 1:
        fail(f"expected 1 match of {old.strip()!r}, found {bc.count(old)}")
    bc = bc.replace(old, new)
    changed.append(new.strip())
LINE = "TW_USE_LEGACY_BATTERY_SERVICES := true"
if LINE not in bc:
    bc += "\n# fix020: read the battery from sysfs; the health HAL does not run in this recovery\n" + LINE + "\n"
    changed.append(LINE)
open(BC, "w").write(bc)

# after both blacklist branches (TW_INPUT_BLACKLIST is passed as a cflag in some modules, so either
# branch may be the compiled one)
OLD = "    free(bl);\n#endif\n#endif\n"
NEW = OLD + ('    // fix020 (tb310fu): SAR proximity channels report key events; never use them as input\n'
             '    if (strncmp(e->deviceName, "aw_sar", 6) == 0) {\n'
             '        LOGI("Blacklisting input device: %s\\n", e->deviceName);\n'
             '        e->ignored = 1;\n'
             '    }\n')
if NEW not in ev:
    if ev.count(OLD) != 1:
        fail(f"default blacklist line not found as expected ({ev.count(OLD)})")
    open(EV, "w").write(ev.replace(OLD, NEW))
    changed.append("aw_sar input blacklist")

print(f"{TAG}: " + (", ".join(changed) if changed else "already"))
