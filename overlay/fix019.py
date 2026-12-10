#!/usr/bin/env python3
# fix019: make the decryption stack actually start and use the right keymaster version
#
# What went wrong (run12 on the tablet; partitions were locked as designed):
#  1. The TEE never started: tb310fu-lockparts.sh called "toybox setprop", but setprop is a toolbox
#     applet ("toybox: Unknown command setprop"), so tb310fu.parts.locked was never set.
#     (Fixed in fix013's lock script: /system/bin/toolbox setprop.)
#  2. keystore2 crash-looped: "Could not find android.system.keystore2.IKeystoreService/default in the
#     VINTF manifest". libvintf only reads /system/etc/vintf/manifest/*.xml when
#     /system/etc/vintf/manifest.xml exists. Added a minimal one (fix019/manifest.xml).
#  3. gatekeeper crash-looped: "Could not get passthrough implementation for
#     android.hardware.gatekeeper@1.0::IGatekeeper/default". Added the stock
#     android.hardware.gatekeeper@1.0-impl.so (fix013 blob list) and ro.hardware.gatekeeper=beanpod
#     (init.recovery.tee.rc), as on stock.
#  4. With 1-3 worked around by hand, keymaster refused the metadata key: "keystore2 Keystore
#     createOperation returned service specific error: -33" (INVALID_KEY_BLOB). The key carries the
#     OS version/patch Android's keymaster runs with. The tablet runs a TrebleDroid GSI, whose
#     rw-system.sh fixSPL() redirects the vendor keymaster's ro.build.version.* reads to values from
#     vbmeta (release 13) and the boot header (2025-03-01); recovery gave 12 / 2025-03-05.
#     fix019/tb310fu-prepdecrypt.sh computes Android's values the same way (or reads a normal ROM's
#     build.prop) and sets them before keymaster starts. It never reports more than Android does.
#  5. The SAR sensor driver (aw9610x) retried its missing firmware every 5 s and flooded dmesg and
#     logcat; fix007 now keeps aw9610x_0.bin, copied back here from the stock vendor (928 bytes).
import os, sys, shutil, hashlib

TAG = "(019)"
ROOT = "/src/device/lenovo/tb310fu/recovery/root"
KIT = "/jobs/tb310fu/overlay/fix019"
STOCK = "/w/ref/stock-vendor-S000909/vendor"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


changed = []
for src, dst, mode in ((os.path.join(KIT, "tb310fu-prepdecrypt.sh"), os.path.join(ROOT, "system/bin/tb310fu-prepdecrypt.sh"), 0o755),
                       (os.path.join(KIT, "manifest.xml"), os.path.join(ROOT, "system/etc/vintf/manifest.xml"), 0o644),
                       (os.path.join(STOCK, "firmware/aw9610x_0.bin"), os.path.join(ROOT, "vendor/firmware/aw9610x_0.bin"), 0o644)):
    if not os.path.isfile(src):
        print(f"!!! PATCH FAILED: {TAG} {src} missing")
        sys.exit(1)
    if os.path.isfile(dst) and sha(src) == sha(dst) and (os.stat(dst).st_mode & 0o777) == mode:
        continue
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    os.chmod(dst, mode)
    changed.append(os.path.relpath(dst, ROOT))
print(f"{TAG}: " + (", ".join(changed) if changed else "already"))
