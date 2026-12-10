#!/usr/bin/env python3
# fix003: make BoardConfig.mk match the real TB310FU and its stock boot image
#
# What was wrong (checked on the tablet with `fastboot getvar all` and against the stock
# S000909 boot.img unpacked with unpack_bootimg.py):
#  - BOARD_BOOTIMAGE_PARTITION_SIZE 41943040 (40 MiB): real boot_a/boot_b are 0x2000000 = 32 MiB.
#  - BOARD_SUPER_PARTITION_SIZE 9126805504: real super is 8192 MiB = 8589934592
#    (group size = super - 4 MiB metadata = 8585740288).
#  - no dtb offset: stock header has "dtb address: 0x4bc80000" (base 0x40078000 + 0x0bc08000).
#  - "Hack: prevent anti rollback" set PLATFORM_SECURITY_PATCH 2099-12-31 and PLATFORM_VERSION
#    16.1.0. The boot header carries these (os_version / os_patch_level). With recovery-as-boot,
#    Android boots this image too, and keymaster would upgrade its keys to 2099. Going back to a
#    normal boot (stock is 12.0.0 / 2025-03, the tablet reports ro.keymaster.xxx.security_patch
#    2025-03-01) could then leave /data undecryptable. Use the stock values.
#  - TW_DEVICE_VERSION named someone else's build.
import sys

TAG = "(003)"
P = "/src/device/lenovo/tb310fu/BoardConfig.mk"
s = open(P).read()
MARK = "# fix003: stock-matching values"
if MARK in s:
    print(f"{TAG}: already")
    sys.exit(0)

edits = [
    ("BOARD_BOOTIMAGE_PARTITION_SIZE := 41943040",
     "BOARD_BOOTIMAGE_PARTITION_SIZE := 33554432"),
    ("BOARD_SUPER_PARTITION_SIZE := 9126805504 # TODO: Fix hardcoded value",
     "BOARD_SUPER_PARTITION_SIZE := 8589934592"),
    ("BOARD_LENOVO_DYNAMIC_PARTITIONS_SIZE := 9122611200 # TODO: Fix hardcoded value",
     "BOARD_LENOVO_DYNAMIC_PARTITIONS_SIZE := 8585740288"),
    ("BOARD_MKBOOTIMG_ARGS += --tags_offset $(BOARD_KERNEL_TAGS_OFFSET)\n",
     "BOARD_MKBOOTIMG_ARGS += --tags_offset $(BOARD_KERNEL_TAGS_OFFSET)\n"
     "BOARD_DTB_OFFSET := 0x0bc08000\n"
     "BOARD_MKBOOTIMG_ARGS += --dtb_offset $(BOARD_DTB_OFFSET)\n"),
    ("# Hack: prevent anti rollback\nPLATFORM_SECURITY_PATCH := 2099-12-31\n"
     "VENDOR_SECURITY_PATCH := 2099-12-31\nPLATFORM_VERSION := 16.1.0\n",
     MARK + " (os_version 12.0.0 / os_patch_level 2025-03, like Lenovo S000909)\n"
     "PLATFORM_SECURITY_PATCH := 2025-03-05\nVENDOR_SECURITY_PATCH := 2025-03-05\n"
     "PLATFORM_VERSION := 12\n"),
    ("TW_DEVICE_VERSION := TWRP by @internetov_dev",
     "TW_DEVICE_VERSION := tb310fu-unofficial"),
]
for old, new in edits:
    c = s.count(old)
    if c != 1:
        print(f"!!! PATCH FAILED: {TAG} expected 1 match, found {c}: {old.splitlines()[0]!r}")
        sys.exit(1)
    s = s.replace(old, new)
open(P, "w").write(s)
print(f"{TAG}: BoardConfig sizes, dtb offset, os version/patch level fixed")
