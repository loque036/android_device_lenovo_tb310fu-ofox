#!/usr/bin/env python3
# fix014: make room for decryption (fix013) in the 32 MiB boot partition
#
# run06 left about 300 KB of headroom (kernel 10.96 MB + gzip ramdisk 22.22 MB, limit 33,484,800
# bytes before the AVB footer). Crypto adds the stock TEE blobs (~670 KB gz) plus TWRP's keystore2,
# servicemanager and vold-side libraries.
#  1. libclang_rt.ubsan_standalone-aarch64-android.so (784 KB, ~234 KB gz): copied unconditionally by
#     bootable/recovery/prebuilt/Android.mk, but no binary or library in the run06 ramdisk lists it
#     as NEEDED (checked with llvm-readelf), so it is dead weight.
#  2. FOX_EXTREME_SIZE_REDUCTION=1: OrangeFox's own pruning; drops the optional extra fonts
#     (Chococooky, Exo2, EuclidFlex, GoogleSans, FiraCode-Medium: ~850 KB) and their theme entries.
#     The default InterDisplay font and Roboto stay.
# update_engine_sideload is kept on purpose: OrangeFox needs it to install A/B OTA (payload) zips.
import os, sys

TAG = "(014)"
MK = "/src/bootable/recovery/prebuilt/Android.mk"
VS = "/src/device/lenovo/tb310fu/vendorsetup.sh"
OLD = "\tRECOVERY_LIBRARY_SOURCE_FILES += $(TARGET_OUT_SHARED_LIBRARIES)/libclang_rt.ubsan_standalone-aarch64-android.so\n"
NEW = "\t# fix014: ubsan runtime not needed by anything in the ramdisk\n"
VS_BODY = "# fix014: OrangeFox pruning (extra fonts) to make room for decryption\nexport FOX_EXTREME_SIZE_REDUCTION=1\n"

if not os.path.isfile(MK) or not os.path.isfile(VS):
    print(f"!!! PATCH FAILED: {TAG} {MK} or {VS} missing")
    sys.exit(1)
mk = open(MK).read()
vs = open(VS).read()
done_mk = NEW in mk and OLD not in mk
done_vs = VS_BODY in vs
if done_mk and done_vs:
    print(f"{TAG}: already")
    sys.exit(0)
if not done_mk:
    if mk.count(OLD) != 1:
        print(f"!!! PATCH FAILED: {TAG} expected 1 match of the arm64 ubsan line, found {mk.count(OLD)}")
        sys.exit(1)
    open(MK, "w").write(mk.replace(OLD, NEW))
if not done_vs:
    with open(VS, "a") as f:
        f.write("\n" + VS_BODY)
print(f"{TAG}: ubsan runtime dropped, FOX_EXTREME_SIZE_REDUCTION=1")
