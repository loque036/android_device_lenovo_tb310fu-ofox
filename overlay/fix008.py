#!/usr/bin/env python3
# fix008: drop the InfoZip "zip" binary to get real headroom under the boot partition limit
#
# Exact error (run02, after fix006/fix007): "error: +/src/out/target/product/tb310fu/boot.img
# too large (33521664 > 33484800)", only 36 KB over. sbin/zip is 338 KB gzipped. OrangeFox uses
# it only to zip logs and settings backups; flashing zips doesn't need it.
# This branch builds zip from source (vendor/recovery/OrangeFox_A12.sh line ~1538 checks
# external/zip/Android.bp first), so FOX_REMOVE_ZIP_BINARY alone is ignored: FOX_EXCLUDE_ZIP
# (make var, sets TW_EXCLUDE_ZIP) is needed too. Expected result: about 300 KB of headroom.
import os, sys

TAG = "(008)"
P = "/src/device/lenovo/tb310fu/BoardConfig.mk"
VS = "/src/device/lenovo/tb310fu/vendorsetup.sh"
MARK = "# fix008: no zip binary"
BC_BLOCK = f"\n{MARK}\nFOX_EXCLUDE_ZIP := 1\n"
VS_BLOCK = f"{MARK}\nexport FOX_EXCLUDE_ZIP=1\nexport FOX_REMOVE_ZIP_BINARY=1\n"

if not os.path.isfile(VS):
    print(f"!!! PATCH FAILED: {TAG} {VS} missing (fix006 not applied?)")
    sys.exit(1)
bc, vs = open(P).read(), open(VS).read()
if MARK in bc and MARK in vs:
    print(f"{TAG}: already")
    sys.exit(0)
if MARK not in bc:
    open(P, "a").write(BC_BLOCK)
if MARK not in vs:
    open(VS, "a").write(VS_BLOCK)
print(f"{TAG}: zip binary excluded")
