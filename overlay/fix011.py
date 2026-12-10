#!/usr/bin/env python3
# fix011: MTP in recovery over FunctionFS (configfs USB)
#
# What was wrong (run05 on device): OrangeFox starts MTP at boot, logs
# "E:[MTP] could not open MTP driver, errno: 2", and the tablet drops off USB entirely (adb too)
# until MTP is switched off in the menu. The kernel has no legacy MTP driver (/dev/mtp_usb), only
# FunctionFS, and the default init.recovery.usb.rc from bootable/recovery/etc only knows the old
# android_usb sysfs interface, so nothing created ffs.mtp or mounted /dev/usb-ffs/mtp.
# Fix: TW_EXCLUDE_DEFAULT_USB_INIT := true and ship our own recovery/root/init.recovery.usb.rc
# (fix011/init.recovery.usb.rc) that adds the ffs.mtp function and binds mtp,adb only once both
# FunctionFS functions are ready (sys.usb.ffs.ready + sys.usb.ffs.mtp.ready).
import os, shutil, sys, filecmp

TAG = "(011)"
D = "/src/device/lenovo/tb310fu"
BC = os.path.join(D, "BoardConfig.mk")
SRC = "/jobs/tb310fu/overlay/fix011/init.recovery.usb.rc"
DST = os.path.join(D, "recovery/root/init.recovery.usb.rc")
LINE = "TW_EXCLUDE_DEFAULT_USB_INIT := true"

if not os.path.isfile(BC) or not os.path.isfile(SRC):
    print(f"!!! PATCH FAILED: {TAG} BoardConfig.mk or {SRC} missing")
    sys.exit(1)
bc = open(BC).read()
done_bc = LINE in bc
done_rc = os.path.isfile(DST) and filecmp.cmp(SRC, DST, shallow=False)
if done_bc and done_rc:
    print(f"{TAG}: already")
    sys.exit(0)
if not done_bc:
    with open(BC, "a") as f:
        f.write("\n# fix011: our own configfs USB rc with FunctionFS MTP\n" + LINE + "\n")
if not done_rc:
    shutil.copyfile(SRC, DST)
print(f"{TAG}: MTP over FunctionFS added (init.recovery.usb.rc, TW_EXCLUDE_DEFAULT_USB_INIT)")
