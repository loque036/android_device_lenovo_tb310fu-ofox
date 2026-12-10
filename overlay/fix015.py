#!/usr/bin/env python3
# fix015: boot control HAL library for slot handling
#
# What was wrong (found by the fix013 library check on the run06 ramdisk): the tree ships
# system/lib64/hw/android.hardware.boot@1.0-impl-1.2-mtkimpl.so, which needs libmtk_bsg.so, but that
# library was not in the ramdisk, so the boot control HAL cannot load in recovery (slot switching
# and A/B zip installs depend on it). Copy it from the read-only stock vendor S000909 dump.
import os, sys, shutil, hashlib

TAG = "(015)"
SRC = "/w/ref/stock-vendor-S000909/vendor/lib64/libmtk_bsg.so"
DST = "/src/device/lenovo/tb310fu/recovery/root/vendor/lib64/libmtk_bsg.so"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


if not os.path.isfile(SRC):
    print(f"!!! PATCH FAILED: {TAG} {SRC} missing")
    sys.exit(1)
if os.path.isfile(DST) and sha(SRC) == sha(DST):
    print(f"{TAG}: already")
    sys.exit(0)
os.makedirs(os.path.dirname(DST), exist_ok=True)
shutil.copyfile(SRC, DST)
os.chmod(DST, 0o644)
if sha(SRC) != sha(DST):
    print(f"!!! PATCH FAILED: {TAG} copy check failed")
    sys.exit(1)
print(f"{TAG}: libmtk_bsg.so added for the boot control HAL")
