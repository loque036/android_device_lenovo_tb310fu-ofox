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
set +e
source build/envsetup.sh
[ -f device/lenovo/tb310fu/vendorsetup.sh ] && source device/lenovo/tb310fu/vendorsetup.sh
set -e
lunch twrp_tb310fu-eng
# recovery ramdisk staging is copied with cp, so files removed from the tree would survive: start it clean
rm -rf out/target/product/tb310fu/recovery out/target/product/tb310fu/ramdisk-recovery* out/target/product/tb310fu/boot.img
ccache -M 20G >/dev/null 2>&1 || true
mka adbd bootimage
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
