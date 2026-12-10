#!/bin/bash
# fix009 (post-build step): give the recovery-as-boot image the stock kernel cmdline
#
# What was wrong (run03): unpack_bootimg shows cmdline
#   'bootopt=64S3,32N2,64N2 buildvariant=user twrpfastboot=1 buildvariant=eng'
# where stock S000909 has 'bootopt=64S3,32N2,64N2 buildvariant=user'. build/make/core/Makefile:909
# always appends "buildvariant=$(TARGET_BUILD_VARIANT)" (eng for recovery builds), and the device
# tree can't override it. With recovery-as-boot, normal Android boots this kernel cmdline too, and
# MediaTek kernels read buildvariant to turn on eng-only debug behaviour (more logging, power cost).
# run04 on device: "twrpfastboot=1" (added by vendor/twrp/config/BoardConfigTWRP.mk) must go too.
# system/core/init/first_stage_init.cpp ForceNormalBoot() returns false whenever it is present, so
# the tablet ignored lk's androidboot.force_normal_boot=1 and always started recovery, never Android.
# It is only meant for images started with "fastboot boot", which Lenovo lk doesn't support anyway.
# Fix: unpack the built image, repack with the same kernel/ramdisk/dtb/offsets/version args
# and the stock cmdline, then re-add the same AVB hash footer the build used (partition size 32 MiB).
# Usage: fix009-repack.sh <image> ; idempotent (prints "(009): already" if the cmdline is already right)
set -e
IMG="$1"; T=$(mktemp -d)
UNPACK=/src/system/tools/mkbootimg/unpack_bootimg.py
MKBOOTIMG=/src/out/host/linux-x86/bin/mkbootimg
AVBTOOL=/src/out/host/linux-x86/bin/avbtool
WANT="bootopt=64S3,32N2,64N2 buildvariant=user"

python3 $UNPACK --boot_img "$IMG" --out $T/u --format=mkbootimg > $T/args 2>/dev/null
if grep -q -- "--cmdline '$WANT'" $T/args; then echo "(009): already"; rm -rf $T; exit 0; fi
grep -qE "buildvariant=eng|twrpfastboot=1" $T/args || { echo "!!! PATCH FAILED: (009) unexpected cmdline: $(grep -o -- "--cmdline '[^']*'" $T/args)"; exit 1; }

FP=$($AVBTOOL info_image --image "$IMG" | sed -n "s/.*com.android.build.boot.fingerprint -> '\(.*\)'/\1/p")
OSV=$($AVBTOOL info_image --image "$IMG" | sed -n "s/.*com.android.build.boot.os_version -> '\(.*\)'/\1/p")
ARGS=$(sed -e "s|--cmdline '[^']*'|--cmdline '$WANT'|" $T/args)
eval $MKBOOTIMG $ARGS --output $T/new.img
$AVBTOOL add_hash_footer --image $T/new.img --partition_size 33554432 --partition_name boot \
  --prop com.android.build.boot.fingerprint:"$FP" --prop com.android.build.boot.os_version:"$OSV"

# verify: only the cmdline may differ, and it must be exactly the stock one
python3 $UNPACK --boot_img $T/new.img --out $T/v --format=mkbootimg > $T/args2 2>/dev/null
grep -q -- "--cmdline '$WANT'" $T/args2 || { echo "!!! PATCH FAILED: (009) cmdline not stock after repack"; exit 1; }
for f in kernel ramdisk dtb; do cmp -s $T/u/$f $T/v/$f || { echo "!!! PATCH FAILED: (009) $f changed in repack"; exit 1; }; done
diff <(sed -e "s|--cmdline '[^']*'||" -e "s|$T/[uv]/||g" $T/args) <(sed -e "s|--cmdline '[^']*'||" -e "s|$T/[uv]/||g" $T/args2) >/dev/null \
  || { echo "!!! PATCH FAILED: (009) header args changed in repack"; exit 1; }
cp $T/new.img "$IMG"; rm -rf $T
echo "(009): cmdline set to stock '$WANT'"
