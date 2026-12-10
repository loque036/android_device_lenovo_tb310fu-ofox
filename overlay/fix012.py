#!/usr/bin/env python3
# fix012: stop two build steps from writing recovery/root/system/bin/toolbox at the same time
#
# What was wrong (run05 on device): every toolbox applet (getprop, setprop, start, stop, ...)
# failed with: CANNOT LINK EXECUTABLE ... invalid maskwords for gnu_hash ... in /system/bin/toolbox.
# The file in the image matched neither build output. bootable/recovery/Android.mk installs the
# recovery variant of toolbox (122840 bytes), and bootable/recovery/prebuilt/Android.mk *also*
# lists the system variant (122904 bytes) in RECOVERY_BINARY_SOURCE_FILES, which relink.sh copies
# to the same path. Ninja ran both in parallel and left a 122904-byte mix with the recovery
# variant's headers: a broken ELF.
# Fix: drop toolbox from RECOVERY_BINARY_SOURCE_FILES, so only the recovery variant is installed.
# The build script also checks after the build that the image's toolbox is byte-identical to the
# recovery variant.
import sys

TAG = "(012)"
MK = "/src/bootable/recovery/prebuilt/Android.mk"
OLD = "RECOVERY_BINARY_SOURCE_FILES += $(TARGET_OUT_EXECUTABLES)/toolbox\n"
NEW = "# fix012: toolbox comes from the recovery variant only (parallel copy raced and corrupted it)\n"
try:
    s = open(MK).read()
except OSError:
    print(f"!!! PATCH FAILED: {TAG} {MK} missing")
    sys.exit(1)
if NEW in s and OLD not in s:
    print(f"{TAG}: already")
    sys.exit(0)
if s.count(OLD) != 1:
    print(f"!!! PATCH FAILED: {TAG} expected exactly one toolbox line, found {s.count(OLD)}")
    sys.exit(1)
open(MK, "w").write(s.replace(OLD, NEW))
print(f"{TAG}: removed the system toolbox from RECOVERY_BINARY_SOURCE_FILES")
