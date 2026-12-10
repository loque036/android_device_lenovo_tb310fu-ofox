#!/bin/bash
# tb310fu: build OrangeFox fox_12.1 (recovery-as-boot -> boot image) inside the build container
# mounts: /src = OrangeFox tree, /jobs = /build/jobs (ro), /w/ref + /w/firmware (ro), /out = output dir
set -e
cd /src
date -u
echo "##### step: patches"
bash /jobs/tb310fu/scripts/tb310fu-ofox-local.sh 2>&1 | tee /tmp/patch.log
if grep -q "PATCH FAILED" /tmp/patch.log; then echo "patches failed, not building"; exit 1; fi
echo "##### step: build"
export ALLOW_MISSING_DEPENDENCIES=true
export FOX_BUILD_DEVICE=tb310fu
export LC_ALL=C
# keep the server's user/host name out of the image fingerprint
export BUILD_USERNAME=builder BUILD_HOSTNAME=builder
set +e
source build/envsetup.sh
[ -f device/lenovo/tb310fu/vendorsetup.sh ] && source device/lenovo/tb310fu/vendorsetup.sh
set -e
lunch twrp_tb310fu-eng
# recovery ramdisk staging is copied with cp, so files removed from the tree would survive: start it clean
rm -rf out/target/product/tb310fu/recovery out/target/product/tb310fu/ramdisk-recovery* out/target/product/tb310fu/boot.img
# build.prop files are not rebuilt when only BUILD_USERNAME changes (run01 left the server user name in
# the fingerprint): delete them and their intermediates so they are regenerated with "builder"
find out/target/product/tb310fu -name build.prop -not -path "*/symbols/*" -delete 2>/dev/null || true
rm -rf out/target/product/tb310fu/obj/ETC/*build.prop_intermediates out/target/product/tb310fu/obj/ETC/*build_prop_intermediates
ccache -M 20G >/dev/null 2>&1 || true
mka adbd bootimage
# fix012 check: the image must carry the recovery variant of toolbox, byte for byte
cmp -s out/target/product/tb310fu/recovery/root/system/bin/toolbox out/soong/.intermediates/system/core/toolbox/toolbox/android_recovery_arm64_armv8-a/toolbox || { echo "!!! PATCH FAILED: (012) recovery toolbox is not the recovery variant"; exit 1; }
date -u
echo "##### step: collect"
P=out/target/product/tb310fu
ls -l $P/*.img $P/*.zip 2>/dev/null || true
mkdir -p /out
cp -v $P/OrangeFox*.zip $P/OrangeFox*.img /out/
echo "##### step: repack"
for i in /out/OrangeFox*.img; do bash /jobs/tb310fu/overlay/fix009-repack.sh "$i"; done
# the installer zip carries its own copy of the image: refresh it so both match
cd /out && Z=$(ls OrangeFox*.zip) && I=$(ls OrangeFox*.img) && N=$(unzip -Z1 "$Z" | grep -E '\.img$' | head -1) && \
  { [ -n "$N" ] && mkdir -p /tmp/z/$(dirname "$N") && cp "$I" "/tmp/z/$N" && (cd /tmp/z && zip -q "/out/$Z" "$N") && echo "zip: updated $N" || echo "zip: no image inside, left as is"; }
cd /out && sha256sum * > SHA256SUMS && cat SHA256SUMS
# privacy check: the server user name must not end up in the image
ME=$(id -un 2>/dev/null); if [ -n "$ME" ] && [ "$ME" != builder ] && grep -rlaq "$ME" /src/out/target/product/tb310fu/recovery/root /src/out/target/product/tb310fu/ramdisk 2>/dev/null; then echo "!!! PATCH FAILED: (build) server user name found in image"; exit 1; fi
