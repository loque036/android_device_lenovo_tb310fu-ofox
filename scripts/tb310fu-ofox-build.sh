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
# fix013 checks: lock script, TEE rc and import, patched recovery binary, and every NEEDED library resolvable
R=out/target/product/tb310fu/recovery/root
# fix017/018 check: UPX only on the allowlisted tools (init in this ramdisk also starts Android)
upx=$(grep -rla "UPX!" $R/system/bin $R/sbin 2>/dev/null | sed 's|.*/||' | sort | tr "\n" " ")
[ "$upx" = "fastbootd magiskboot update_engine_sideload " ] || { echo "!!! PATCH FAILED: (017/018) UPX-packed set is '$upx', expected exactly fastbootd magiskboot update_engine_sideload"; exit 1; }
for b in init recovery adbd linker64 toolbox toybox sh keystore2; do f=$(find $R/system/bin -maxdepth 1 -name $b -type f); [ -z "$f" ] || ! grep -aq "UPX!" $f || { echo "!!! PATCH FAILED: (017/018) $b is UPX-packed"; exit 1; }; done
for f in system/bin/tb310fu-lockparts.sh system/bin/tb310fu-prepdecrypt.sh system/etc/vintf/manifest.xml vendor/lib64/hw/android.hardware.gatekeeper@1.0-impl.so init.recovery.tee.rc vendor/bin/teei_daemon vendor/bin/hw/android.hardware.keymaster@4.1-service.beanpod vendor/bin/hw/android.hardware.gatekeeper@1.0-service vendor/lib64/hw/gatekeeper.beanpod.so system/bin/keystore2; do
  [ -e "$R/$f" ] || { echo "!!! PATCH FAILED: (013) $f missing from the ramdisk"; exit 1; }
done
grep -q "toolbox setprop tb310fu.parts.locked 1" $R/system/bin/tb310fu-lockparts.sh && grep -q "tb310fu.km.props=1" $R/init.recovery.tee.rc || { echo "!!! PATCH FAILED: (019) lock gate or keymaster gate missing"; exit 1; }
grep -q "^import /init.recovery.tee.rc" $R/init.recovery.mt8786.rc || { echo "!!! PATCH FAILED: (013) tee rc not imported"; exit 1; }
grep -aq "fix013: unable to keep" $R/system/bin/recovery || { echo "!!! PATCH FAILED: (013) recovery binary lacks the keep-locked patch"; exit 1; }
RE=$(ls -d prebuilts/clang/host/linux-x86/clang-*/bin/llvm-readelf | head -1)
miss=0
for e in $(find $R/system/bin $R/system/lib64 $R/vendor/bin $R/vendor/lib64 -type f); do
  for l in $($RE -d "$e" 2>/dev/null | sed -n 's/.*Shared library: \[\(.*\)\]/\1/p'); do
    [ -e $R/system/lib64/$l ] || [ -e $R/vendor/lib64/$l ] || [ -e $R/vendor/lib64/hw/$l ] || [ -e $R/system/lib64/hw/$l ] || { case "$e" in */keystore_cli_v2|*/openaes) echo "warning: missing lib $l (${e##*/}: unused, encrypted backups are compiled out)";; *) echo "missing lib: $l (needed by ${e#$R/})"; miss=1;; esac; }
  done
done
[ $miss = 0 ] || { echo "!!! PATCH FAILED: (013/014) libraries missing from the ramdisk"; exit 1; }
# fix024: every theme XML in the final ramdisk must parse (OrangeFox edits them after our fixes)
python3 -c "import glob,re,sys,xml.etree.ElementTree as E
bad=[]
for p in [q for q in glob.glob(\"$R/twres/**/*.xml\", recursive=True) if \"/themes/sed/\" not in q]:  # sed/: templates OrangeFox fills in at runtime
    try: E.fromstring(re.sub(r'(\s)([0-9][A-Za-z0-9_]*)=', r'\1n\2=', open(p, errors=\"ignore\").read()).encode())  # OrangeFox uses attribute names like 100=, which its parser allows
    except Exception as e: bad.append(p+\": \"+str(e))
print(\"\\n\".join(bad) or \"theme XML OK\"); sys.exit(1 if bad else 0)" || { echo "!!! PATCH FAILED: (024) broken theme XML in the ramdisk"; exit 1; }
echo "fix013/014 checks OK"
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
