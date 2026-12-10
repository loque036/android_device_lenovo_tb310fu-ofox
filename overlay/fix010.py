#!/usr/bin/env python3
# fix010: stop the device tree's stock-recovery dump from overwriting the binaries OrangeFox builds
#
# What was wrong (run04 on device): recovery service crash loop, "exited with status 1" every 5 s;
# logcat: CANNOT LINK EXECUTABLE "/system/bin/recovery": library "librecovery_ui.so" not found.
# The reference tree (killzsh d5efdc8) ships Lenovo's stock AOSP recovery files in
# recovery/root/system/{bin,etc,lib64}. They are copied over the build's own output, so the image
# had stock /system/bin/recovery (needs stock-only libs) plus stock linker64/sh/toybox/etc.
# Removed: every file here that the build also produces (its unstripped copy is in
# out/target/product/tb310fu/symbols/recovery/root or obj/), and the stock ld.config.txt, which
# describes the stock recovery's linker namespaces, not OrangeFox's.
# Kept (tree-only, MediaTek-specific): boot-control and fastboot HALs, mtk_plpath_utils + rc,
# snapuserd + snapuserd.rc, init.recovery.mt*.rc, cgroups.json, our recovery.fstab (fix004),
# first_stage_ramdisk/ (byte-identical to stock) and vendor/.
import os, sys

TAG = "(010)"
R = "/src/device/lenovo/tb310fu/recovery/root"
remove = [
    "system/bin/recovery", "system/bin/linker64", "system/bin/sh", "system/bin/toybox",
    "system/bin/toolbox", "system/bin/minadbd", "system/bin/fastbootd",
    "system/bin/update_engine_sideload", "system/bin/ziptool", "system/bin/watchdogd",
    "system/bin/make_f2fs", "system/bin/sload_f2fs", "system/bin/mke2fs",
    "system/etc/mke2fs.conf", "system/etc/ueventd.rc", "system/etc/ld.config.txt",
    "system/lib64/hw/android.hardware.health@2.0-impl-2.1.so",
    "system/lib64/hw/android.hardware.health@2.0-impl-default.so",
]
keep = [
    "system/bin/mtk_plpath_utils", "mtk-plpath-utils.rc", "system/bin/snapuserd", "snapuserd.rc",
    "system/lib64/hw/android.hardware.boot@1.0-impl-1.2-mtkimpl.so",
    "system/lib64/hw/android.hardware.fastboot@1.0-impl-mtk.so",
    "system/etc/recovery.fstab", "init.recovery.mt6768.rc", "init.recovery.mt8786.rc",
]
# lexists: fix018 turns system/bin/snapuserd into a symlink to the first-stage copy
missing = [k for k in keep if not os.path.lexists(os.path.join(R, k))]
if missing:
    print(f"!!! PATCH FAILED: {TAG} expected files missing: {missing}")
    sys.exit(1)
present = [f for f in remove if os.path.exists(os.path.join(R, f))]
if not present:
    print(f"{TAG}: already")
    sys.exit(0)
for f in present:
    os.remove(os.path.join(R, f))
print(f"{TAG}: removed {len(present)} stock recovery files that shadowed built ones")
