#!/usr/bin/env python3
# fix004: safe recovery.fstab (no device-unique partitions, correct A/B slot flags)
#
# What was wrong: the imported recovery/root/system/etc/recovery.fstab is the stock Android
# fstab. It lists nvdata, nvcfg, protect1/2 and persist as "formattable", plus nvram, proinfo,
# seccfg and lk as raw partitions. In TWRP/OrangeFox that puts them in the Wipe/Format/Restore
# menus, one tap from erasing calibration and identity data that stock firmware can't
# recreate. It also names partitions this tablet doesn't have (lk2, tee1/2, scp1/2, sspm_1/2,
# gz1/2, md1dsp) and lacks slotselect on dtbo/vbmeta*, while `fastboot getvar all` shows
# has-slot:dtbo/vbmeta/vbmeta_system/vbmeta_vendor = yes.
# Fix: replace it with overlay/fix004/recovery.fstab (only system/vendor/product, metadata on
# md_udc as the tablet mounts it, data, boot, dtbo and the vbmeta partitions).
# first_stage_ramdisk/fstab.* are NOT touched: they're byte-identical to stock S000909, and
# normal Android boot uses them.
import shutil, sys, filecmp, os

TAG = "(004)"
SRC = "/jobs/tb310fu/overlay/fix004/recovery.fstab"
DST = "/src/device/lenovo/tb310fu/recovery/root/system/etc/recovery.fstab"
if not os.path.isfile(SRC) or not os.path.isfile(DST):
    print(f"!!! PATCH FAILED: {TAG} missing {SRC if not os.path.isfile(SRC) else DST}")
    sys.exit(1)
if filecmp.cmp(SRC, DST, shallow=False):
    print(f"{TAG}: already")
    sys.exit(0)
shutil.copyfile(SRC, DST)
bad = [w for w in ("nvram", "nvdata", "nvcfg", "protect1", "protect2", "persist", "proinfo", "seccfg", "/lk ")
       if any(w in l for l in open(DST) if not l.startswith("#"))]
if bad:
    print(f"!!! PATCH FAILED: {TAG} forbidden partitions still listed: {bad}")
    sys.exit(1)
print(f"{TAG}: recovery.fstab replaced (critical partitions excluded)")
