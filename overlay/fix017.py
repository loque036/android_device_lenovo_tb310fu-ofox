#!/usr/bin/env python3
# fix017: no UPX packing of recovery executables
#
# What was wrong (run09, the build script's fix012 check): "!!! PATCH FAILED: (012) recovery toolbox
# is not the recovery variant". The image's toolbox was 45568 bytes instead of 122840: with
# FOX_EXTREME_SIZE_REDUCTION (fix014), OrangeFox also sets FOX_COMPRESS_EXECUTABLES=1 and packs every
# executable over 64 KB in /sbin and /system/bin with UPX, including init, recovery, adbd, linker-
# dependent services and keystore2 (vendor/recovery/OrangeFox_vendor.sh, compress_some_executables).
# With recovery-as-boot this ramdisk's init also starts Android, so a UPX-packed init that fails to
# run would leave neither Android nor recovery booting. The space is not needed: fix016 alone fits
# with about 290 KB to spare (simulated on the run07 ramdisk without UPX).
# Fix: export FOX_COMPRESS_EXECUTABLES=0 (OrangeFox only sets its default when the variable is empty,
# and skips packing when it is "0"). The font pruning of fix014 stays.
import os, sys

TAG = "(017)"
VS = "/src/device/lenovo/tb310fu/vendorsetup.sh"
BODY = "# fix017: never UPX-pack recovery executables (init also boots Android)\nexport FOX_COMPRESS_EXECUTABLES=0\n"

if not os.path.isfile(VS):
    print(f"!!! PATCH FAILED: {TAG} {VS} missing")
    sys.exit(1)
vs = open(VS).read()
if BODY in vs:
    print(f"{TAG}: already")
    sys.exit(0)
with open(VS, "a") as f:
    f.write("\n" + BODY)
print(f"{TAG}: FOX_COMPRESS_EXECUTABLES=0")
