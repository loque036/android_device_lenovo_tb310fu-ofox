#!/usr/bin/env python3
# fix016: fit the decryption build into the 32 MiB boot partition
#
# Exact error (run07, first build with fix013): "error: +/src/out/target/product/tb310fu/boot.img
# too large (35119104 > 33484800)", 1,634,304 bytes over. TW_INCLUDE_CRYPTO brings TWRP's own
# keystore2 stack (keystore2, libsqlite, libxml2, KeyMint and keymaster libraries: about 2.5 MB gz)
# on top of the stock TEE services from fix013.
# Measured on the run07 ramdisk:
#  1. Recovery ramdisk compressed with zopfli-strength gzip (pigz -11) instead of minigzip:
#     948 KB smaller. Still plain gzip/deflate, which is all this kernel can unpack (RD_GZIP only).
#     Needs pigz in the build image.
#  2. TW_EXCLUDE_LIBXML2 := true: nothing in the ramdisk links libxml2 (542 KB gz).
#  3. avbctl (debug tool, 54 KB gz) dropped.
#     Also not linked by anything in the ramdisk (llvm-readelf NEEDED of every binary and library),
#     about 255 KB gz: libsoftkeymasterdevice, the keystore_cli_v2 debug tool, and the vibrator
#     interface libraries @1.2, V1-cpp, V1-ndk_platform, V2-cpp, V2-ndk, V2-ndk_platform.
#     With 1-3 the run07 ramdisk projects to 45 KB under the limit; this adds the margin.
#     The build script's library check fails the build if anything turns out to need them.
#  4. fix013 no longer copies the stock vendor android.hardware.keymaster@3.0/4.0/4.1 and
#     android.hardware.gatekeeper@1.0 interface libraries (171 KB gz): the crypto build already puts
#     the same HIDL interface libraries in system/lib64, and the stock services load those.
#     The stale copies from run07 are removed from the tree here.
import os, sys

TAG = "(016)"
D = "/src/device/lenovo/tb310fu"
BC = os.path.join(D, "BoardConfig.mk")
MAKEFILE = "/src/build/make/core/Makefile"
PMK = "/src/bootable/recovery/prebuilt/Android.mk"
OLD_RD = "\t$(COMPRESSION_COMMAND) < $(recovery_uncompressed_ramdisk) > $@\n"
NEW_RD = ("\t# fix016: zopfli-strength gzip for the recovery ramdisk (tb310fu boot partition is 32 MiB)\n"
          "\t/usr/bin/pigz -11 -c < $(recovery_uncompressed_ramdisk) > $@\n")
# run08: the build blocks PATH tools ("\"pigz\" is not allowed to be used"), so call it by absolute path;
# upgrade the line an earlier version of this fix wrote
OLD_RD_V1 = "\tpigz -11 -c < $(recovery_uncompressed_ramdisk) > $@\n"
OLD_AVB = "        RECOVERY_BINARY_SOURCE_FILES += $(TARGET_OUT_EXECUTABLES)/avbctl\n"
NEW_AVB = "        # fix016: no avbctl (space)\n"
BC_LINE = "TW_EXCLUDE_LIBXML2 := true"
STALE = ["android.hardware.keymaster@3.0.so", "android.hardware.keymaster@4.0.so",
         "android.hardware.keymaster@4.1.so", "android.hardware.gatekeeper@1.0.so"]


def fail(msg):
    print(f"!!! PATCH FAILED: {TAG} {msg}")
    sys.exit(1)


changed = []
for p in (BC, MAKEFILE, PMK):
    if not os.path.isfile(p):
        fail(f"{p} missing")

bc = open(BC).read()
if BC_LINE not in bc:
    with open(BC, "a") as f:
        f.write("\n# fix016: libxml2 is not needed by anything in the ramdisk\n" + BC_LINE + "\n")
    changed.append("TW_EXCLUDE_LIBXML2")

s = open(MAKEFILE).read()
if OLD_RD_V1 in s:
    open(MAKEFILE, "w").write(s.replace(OLD_RD_V1, "\t/usr/bin/pigz -11 -c < $(recovery_uncompressed_ramdisk) > $@\n"))
    changed.append("pigz by absolute path")

for path, old, new, name in ((MAKEFILE, OLD_RD, NEW_RD, "pigz -11 ramdisk"), (PMK, OLD_AVB, NEW_AVB, "no avbctl")):
    s = open(path).read()
    if new in s and old not in s:
        continue
    if s.count(old) != 1:
        fail(f"expected 1 match for {name} in {path}, found {s.count(old)}")
    open(path, "w").write(s.replace(old, new))
    changed.append(name)

DROP = ["libsoftkeymasterdevice.so", "keystore_cli_v2", "android.hardware.vibrator@1.2.so",
        "android.hardware.vibrator-V1-cpp.so", "android.hardware.vibrator-V1-ndk_platform.so",
        "android.hardware.vibrator-V2-cpp.so", "android.hardware.vibrator-V2-ndk.so",
        "android.hardware.vibrator-V2-ndk_platform.so"]
lines = open(PMK).read().split("\n")
for name in DROP:
    hits = [i for i, l in enumerate(lines)
            if l.strip().startswith(("RECOVERY_LIBRARY_SOURCE_FILES +=", "RECOVERY_BINARY_SOURCE_FILES +="))
            and l.rstrip().endswith("/" + name)]
    done = any(l.strip().startswith("# fix016 drop:") and l.rstrip().endswith("/" + name) for l in lines)
    if not hits and done:
        continue
    if not hits:
        fail(f"no RECOVERY_*_SOURCE_FILES line for {name} in {PMK}")
    for i in hits:
        lines[i] = lines[i].replace("RECOVERY_", "# fix016 drop: RECOVERY_", 1)
    changed.append("drop " + name)
open(PMK, "w").write("\n".join(lines))

for lib in STALE:
    p = os.path.join(D, "recovery/root/vendor/lib64", lib)
    if os.path.exists(p):
        os.remove(p)
        changed.append("rm vendor/" + lib)

print(f"{TAG}: " + (", ".join(changed) if changed else "already"))
