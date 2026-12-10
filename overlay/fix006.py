#!/usr/bin/env python3
# fix006: shrink the recovery so it fits the 32 MiB boot partition
#
# Exact error (run01): "error: +/src/out/target/product/tb310fu/boot.img too large
# (41322496 > 33484800)". The kernel only unpacks gzip ramdisks (kernel config: CONFIG_RD_GZIP=y,
# RD_LZMA/RD_XZ/RD_LZ4 not set), so the content itself has to shrink by about 7.5 MiB compressed.
# Measured gzip -9 savings from the run01 ramdisk:
#   extra CJK font wqy-microhei 2272 KB + extra languages 591 KB  -> TW_EXTRA_LANGUAGES := false
#   nano + terminfo (+ libssh/libncurses) about 741+ KB             -> TW_EXCLUDE_NANO := true, FOX_EXCLUDE_NANO_EDITOR
#   ntfs-3g 197 KB                                                 -> TW_INCLUDE_NTFS_3G := false (exFAT/FAT still work)
#   bash 698 KB                                                    -> FOX_REMOVE_BASH (OrangeFox falls back to sh)
# Unused vendor modules and firmware are removed by fix007.
import os, sys

TAG = "(006)"
P = "/src/device/lenovo/tb310fu/BoardConfig.mk"
VS = "/src/device/lenovo/tb310fu/vendorsetup.sh"
VS_BODY = """# fix006: OrangeFox size options (read from the environment by vendor/recovery/OrangeFox_A12.sh)
export FOX_REMOVE_BASH=1
export FOX_USE_BASH_SHELL=0
export FOX_ASH_IS_BASH=0
export FOX_EXCLUDE_NANO_EDITOR=1
export FOX_USE_NANO_EDITOR=0
"""
s = open(P).read()
edits = [("TW_EXCLUDE_NANO := false", "TW_EXCLUDE_NANO := true"),
         ("TW_EXTRA_LANGUAGES := true", "TW_EXTRA_LANGUAGES := false"),
         ("TW_INCLUDE_NTFS_3G := true", "TW_INCLUDE_NTFS_3G := false")]
done_bc = all(new in s and old not in s for old, new in edits)
# fix008 appends its own block to vendorsetup.sh, so only check that ours is present
done_vs = os.path.isfile(VS) and VS_BODY in open(VS).read()
if done_bc and done_vs:
    print(f"{TAG}: already")
    sys.exit(0)
if not done_bc:
    for old, new in edits:
        if s.count(old) != 1:
            print(f"!!! PATCH FAILED: {TAG} expected 1 match of {old!r}, found {s.count(old)}")
            sys.exit(1)
        s = s.replace(old, new)
    open(P, "w").write(s)
if not done_vs:
    rest = open(VS).read() if os.path.isfile(VS) else ""
    open(VS, "w").write(VS_BODY + rest)
print(f"{TAG}: size options set (no extra languages, nano, ntfs-3g, bash)")
