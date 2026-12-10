#!/usr/bin/env python3
# fix005: OrangeFox settings for the TB310FU
#
# What was missing: the imported tree is plain TWRP. OrangeFox fox_12.1 falls back to defaults
# meant for 1080x1920 phones (OF_SCREEN_H "1920", OF_STATUS_H "72" in
# bootable/recovery/orangefox.mk). It also doesn't know this is a virtual A/B device
# (ro.virtual_ab.enabled=true on the tablet), so it would treat OTA/flash flows wrongly.
# Fix: append an OrangeFox block to BoardConfig.mk. The panel is 800x1340 portrait.
import sys

TAG = "(005)"
P = "/src/device/lenovo/tb310fu/BoardConfig.mk"
MARK = "# fix005: OrangeFox"
BLOCK = f"""
{MARK}
FOX_VIRTUAL_AB_DEVICE := 1
FOX_BUILD_TYPE := Unofficial
OF_MAINTAINER := loque036
OF_SCREEN_H := 1340
OF_STATUS_H := 48
OF_NO_TREBLE_COMPATIBILITY_CHECK := 1
OF_USE_GREEN_LED := 0
OF_FLASHLIGHT_ENABLE := 0
"""
s = open(P).read()
if MARK in s:
    print(f"{TAG}: already")
    sys.exit(0)
if s.count("# TWRP Configuration") != 1:
    print(f"!!! PATCH FAILED: {TAG} BoardConfig.mk layout unexpected")
    sys.exit(1)
open(P, "a").write(BLOCK)
print(f"{TAG}: OrangeFox block added")
