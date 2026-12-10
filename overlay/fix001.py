#!/usr/bin/env python3
# fix001: import the TB310FU TWRP device tree into the OrangeFox tree as device/lenovo/tb310fu
#
# What was missing: fox_12.1 has no tree for the Lenovo Tab M9 (TB310FU, board t6100a_wifi).
# Exact problem: `lunch twrp_tb310fu-eng` -> "Cannot locate config makefile for product twrp_tb310fu".
# Fix: copy killzsh/twrp_tb310fu (commit d5efdc8, 2025-07-20; recovery-as-boot, header v2,
# matches the stock boot layout) and rename its codename "m9" to "tb310fu" so the product,
# device path and lunch target all use the real device name.
# Values that are wrong in that tree are fixed by later fixes (fix002+), not here.
import os, shutil, sys

SRC_REF = "/w/ref/killzsh_twrp_tb310fu"
DST = "/src/device/lenovo/tb310fu"
TAG = "(001)"

if os.path.isfile(os.path.join(DST, "twrp_tb310fu.mk")):
    print(f"{TAG}: already")
    sys.exit(0)
if not os.path.isdir(SRC_REF):
    print(f"!!! PATCH FAILED: {TAG} reference tree {SRC_REF} missing")
    sys.exit(1)

shutil.copytree(SRC_REF, DST, ignore=shutil.ignore_patterns(".git"), symlinks=True)
os.rename(os.path.join(DST, "twrp_m9.mk"), os.path.join(DST, "twrp_tb310fu.mk"))

TEXT_EXT = (".mk", ".bp", ".rc", ".md", ".txt", ".fstab")
repl = [
    ("device/lenovo/m9", "device/lenovo/tb310fu"),
    ("twrp_m9", "twrp_tb310fu"),
    ("PRODUCT_DEVICE := m9", "PRODUCT_DEVICE := tb310fu"),
    ("ifeq ($(TARGET_DEVICE),m9)", "ifeq ($(TARGET_DEVICE),tb310fu)"),
]
changed = 0
for root, _, files in os.walk(DST):
    for f in files:
        p = os.path.join(root, f)
        if not f.endswith(TEXT_EXT) or os.path.islink(p):
            continue
        s = open(p, encoding="utf-8", errors="surrogateescape").read()
        n = s
        for a, b in repl:
            n = n.replace(a, b)
        if n != s:
            open(p, "w", encoding="utf-8", errors="surrogateescape").write(n)
            changed += 1

# sanity: nothing should still point at the old codename path
for root, _, files in os.walk(DST):
    for f in files:
        p = os.path.join(root, f)
        if f.endswith(TEXT_EXT) and not os.path.islink(p):
            if "device/lenovo/m9" in open(p, encoding="utf-8", errors="surrogateescape").read():
                print(f"!!! PATCH FAILED: {TAG} leftover device/lenovo/m9 in {p}")
                sys.exit(1)
print(f"{TAG}: imported tree, renamed m9 -> tb310fu in {changed} files")
