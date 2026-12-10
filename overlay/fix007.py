#!/usr/bin/env python3
# fix007: drop vendor kernel modules and firmware the recovery never uses
#
# Why: part of the run01 size fix ("boot.img too large (41322496 > 33484800)"), see fix006.
#  - recovery/root/vendor/lib/modules/ (wlan_drv_gen4m, wmt_drv, bt, fm, gps, met, fpsgo, ...):
#    1640 KB gzipped. Nothing loads them: the tree doesn't set TW_LOAD_VENDOR_MODULES, and the
#    stock S000909 boot ramdisk has no .ko files at all.
#  - recovery/root/vendor/firmware: Wi-Fi/BT/FM patches (soc1_0_*, mt6631_*), gt9886_* touch
#    firmware for other MTK boards, audio amp (aw*, fs1801) and camera (lib3a.ccu) blobs:
#    about 1560 KB gzipped, with no matching hardware use in recovery.
# Kept: FT8201* + Conf_MultipleTest.ini (FocalTech in-cell touch panel firmware; the driver may
# request it at probe, and the recovery needs touch) and everything else (vendor/thh keymaster TA).
import glob, os, shutil, sys

TAG = "(007)"
V = "/src/device/lenovo/tb310fu/recovery/root/vendor"
mods = os.path.join(V, "lib", "modules")
fw = os.path.join(V, "firmware")
patterns = ["soc1_0_*", "mt6631_*", "gt9886_*", "aw*", "fs1801.fsm", "lib3a.ccu"]
# aw9610x* is the SAR sensor firmware: without it the driver retries every 5 s and floods the logs (fix019)
victims = [p for pat in patterns for p in glob.glob(os.path.join(fw, pat)) if not os.path.basename(p).startswith("aw9610x")]

if not os.path.isdir(fw):
    print(f"!!! PATCH FAILED: {TAG} {fw} missing")
    sys.exit(1)
if not glob.glob(os.path.join(fw, "FT8201*")):
    print(f"!!! PATCH FAILED: {TAG} touch firmware FT8201* not found, refusing to trim blindly")
    sys.exit(1)
if not os.path.isdir(mods) and not victims:
    print(f"{TAG}: already")
    sys.exit(0)
if os.path.isdir(mods):
    shutil.rmtree(mods)
for p in victims:
    os.remove(p)
lib = os.path.join(V, "lib")
if os.path.isdir(lib) and not os.listdir(lib):
    os.rmdir(lib)
print(f"{TAG}: removed vendor modules and {len(victims)} unused firmware files; kept FT8201 touch firmware")
