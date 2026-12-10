#!/usr/bin/env python3
# fix013: /data decryption in OrangeFox (metadata encryption + FBE v2, Microtrust beanpod TEE)
#
# What was wrong (run05/run06 on device): /data does not mount (EINVAL) because userdata uses
# metadata encryption (fstab: fileencryption=aes-256-xts:aes-256-cts:v2,
# keydirectory=/metadata/vold/metadata_encryption) and the build had no crypto support.
#
# Fix:
#  1. BoardConfig: TW_INCLUDE_CRYPTO, TW_INCLUDE_CRYPTO_FBE, TW_INCLUDE_FBE_METADATA_DECRYPT,
#     BOARD_USES_METADATA_PARTITION, TW_USE_FSCRYPT_POLICY := 2.
#  2. The stock TEE services and their vendor libs (keymaster 4.1 beanpod, gatekeeper 1.0,
#     teei_daemon), copied from the read-only stock vendor S000909 dump (/w/ref, not in this kit).
#     The TAs in vendor/thh/ta are already in the tree and identical to stock.
#  3. init.recovery.tee.rc (imported from init.recovery.mt8786.rc) + tb310fu-lockparts.sh.
#
# Safety (user OK 2026-12-10, "Yes, read-only lock"): libteei_daemon_vfs does file I/O for the
# secure world, including raw proinfo and persist. Before the TEE starts, every critical partition
# is made read-only in the kernel (BLKROSET) and the TEE only starts if that succeeded.
#  4. TWRP's TWPartitionManager::Unlock_Block_Partitions() clears the read-only flag on EVERY block
#     device (at startup, after installs, repacks, ...), which would undo the lock. It is patched to
#     re-lock the same list instead of unlocking it.
import os, sys, shutil, hashlib

TAG = "(013)"
D = "/src/device/lenovo/tb310fu"
BC = os.path.join(D, "BoardConfig.mk")
ROOT = os.path.join(D, "recovery/root")
KIT = "/jobs/tb310fu/overlay/fix013"
STOCK = "/w/ref/stock-vendor-S000909/vendor"
PM = "/src/bootable/recovery/partitionmanager.cpp"


def fail(msg):
    print(f"!!! PATCH FAILED: {TAG} {msg}")
    sys.exit(1)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


changed = []

# ---- 1. BoardConfig
BC_BLOCK = """
# fix013: decryption (metadata encryption + FBE v2, Microtrust beanpod keymaster 4.1)
TW_INCLUDE_CRYPTO := true
TW_INCLUDE_CRYPTO_FBE := true
TW_INCLUDE_FBE_METADATA_DECRYPT := true
BOARD_USES_METADATA_PARTITION := true
TW_USE_FSCRYPT_POLICY := 2
"""
if not os.path.isfile(BC):
    fail("BoardConfig.mk missing")
bc = open(BC).read()
if "# fix013:" not in bc:
    for key in ("TW_INCLUDE_CRYPTO ", "TW_INCLUDE_CRYPTO_FBE", "TW_INCLUDE_FBE_METADATA_DECRYPT",
                "BOARD_USES_METADATA_PARTITION", "TW_USE_FSCRYPT_POLICY"):
        if key in bc:
            fail(f"BoardConfig already sets {key.strip()} somewhere else; check by hand")
    with open(BC, "a") as f:
        f.write(BC_BLOCK)
    changed.append("BoardConfig")

# ---- 2. stock TEE blobs
BLOBS = [
    ("bin/teei_daemon", 0o755),
    ("bin/hw/android.hardware.keymaster@4.1-service.beanpod", 0o755),
    ("bin/hw/android.hardware.gatekeeper@1.0-service", 0o755),
    ("lib64/hw/gatekeeper.beanpod.so", 0o644),
    ("lib64/hw/android.hardware.gatekeeper@1.0-impl.so", 0o644),  # fix019: passthrough impl the service loads
    ("lib64/libteei_daemon_vfs.so", 0o644),
    ("lib64/libTEECommon.so", 0o644),
    ("lib64/libimsg_log.so", 0o644),
    ("lib64/libkeymaster_messages.so", 0o644),
    ("lib64/libkeymaster_portable.so", 0o644),
    ("lib64/libkeymaster4.so", 0o644),
    ("lib64/libkeymaster41.so", 0o644),
    ("lib64/libkeymaster4support.so", 0o644),
    ("lib64/libkeymaster4_1support.so", 0o644),
    ("lib64/libpuresoftkeymasterdevice.so", 0o644),
    ("lib64/libsoft_attestation_cert.so", 0o644),
    ("lib64/libcppbor_external.so", 0o644),
    ("lib64/libcppcose_rkp.so", 0o644),
    # the HIDL interface libraries (keymaster@3.0/4.0/4.1, gatekeeper@1.0) come from the crypto build
    # in system/lib64 (fix016)
]
for rel, mode in BLOBS:
    src = os.path.join(STOCK, rel)
    dst = os.path.join(ROOT, "vendor", rel)
    if not os.path.isfile(src):
        fail(f"stock blob missing: {src}")
    if os.path.isfile(dst) and sha(src) == sha(dst) and (os.stat(dst).st_mode & 0o777) == mode:
        continue
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    os.chmod(dst, mode)
    if sha(src) != sha(dst):
        fail(f"copy check failed for {rel}")
    changed.append("vendor/" + rel)

# ---- 3. rc + lock script
for name, dst, mode in (("init.recovery.tee.rc", os.path.join(ROOT, "init.recovery.tee.rc"), 0o644),
                        ("tb310fu-lockparts.sh", os.path.join(ROOT, "system/bin/tb310fu-lockparts.sh"), 0o755)):
    src = os.path.join(KIT, name)
    if not os.path.isfile(src):
        fail(f"{src} missing")
    if os.path.isfile(dst) and sha(src) == sha(dst) and (os.stat(dst).st_mode & 0o777) == mode:
        continue
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    os.chmod(dst, mode)
    changed.append(name)

HW_RC = os.path.join(ROOT, "init.recovery.mt8786.rc")  # ro.hardware=mt8786 (seen in run06 recovery.log)
IMPORT = "import /init.recovery.tee.rc\n"
if not os.path.isfile(HW_RC):
    fail(f"{HW_RC} missing")
rc = open(HW_RC).read()
if IMPORT not in rc:
    open(HW_RC, "w").write("# fix013: TEE for decryption\n" + IMPORT + "\n" + rc)
    changed.append("init.recovery.mt8786.rc import")

# ---- 4. keep the critical partitions locked in Unlock_Block_Partitions()
MARK = "// fix013: tb310fu keep-locked list"
if not os.path.isfile(PM):
    fail(f"{PM} missing")
pm = open(PM).read()
if MARK not in pm:
    old_head = "void TWPartitionManager::Unlock_Block_Partitions() {\n\tint fd, OFF = 0;\n"
    old_loop = ("\t\t\t\tstd::string block_device = block_path + de->d_name;\n")
    if pm.count(old_head) != 1 or pm.count(old_loop) != 1:
        fail(f"Unlock_Block_Partitions() not found as expected "
             f"(head {pm.count(old_head)}, loop {pm.count(old_loop)})")
    new_head = (
        "#include <set>\n#include <climits>\n#include <cstdlib>\n"
        + MARK + "\n"
        "// The critical partitions are made read-only by tb310fu-lockparts.sh before the TEE starts.\n"
        "// Instead of clearing that flag, re-apply it here (BLKROSET 1) and leave them alone.\n"
        "static std::set<std::string> tb310fu_locked_devices() {\n"
        "\tstatic const char* const names[] = {\n"
        "\t\t\"nvram\", \"nvdata\", \"nvcfg\", \"protect1\", \"protect2\", \"persist\", \"seccfg\", \"proinfo\",\n"
        "\t\t\"lk_a\", \"lk_b\", \"frp\", \"otp\", \"sec1\", \"lenovocust\", \"lenovolock\", \"lenovoraw\",\n"
        "\t\t\"tee_a\", \"tee_b\", \"preloader_a\", \"preloader_b\", NULL };\n"
        "\tstd::set<std::string> out;\n"
        "\tout.insert(\"/dev/block/mmcblk0boot0\");\n"
        "\tout.insert(\"/dev/block/mmcblk0boot1\");\n"
        "\tfor (int i = 0; names[i]; i++) {\n"
        "\t\tchar rp[PATH_MAX];\n"
        "\t\tstd::string link = std::string(\"/dev/block/by-name/\") + names[i];\n"
        "\t\tif (realpath(link.c_str(), rp))\n"
        "\t\t\tout.insert(rp);\n"
        "\t}\n"
        "\treturn out;\n"
        "}\n\n"
        + old_head +
        "\tconst std::set<std::string> keep_locked = tb310fu_locked_devices();\n"
    )
    new_loop = (
        old_loop +
        "\t\t\t\tif (keep_locked.count(block_device)) {\n"
        "\t\t\t\t\tint ON = 1;\n"
        "\t\t\t\t\tint lfd = open(block_device.c_str(), O_RDONLY | O_CLOEXEC);\n"
        "\t\t\t\t\tif (lfd >= 0) {\n"
        "\t\t\t\t\t\tif (ioctl(lfd, BLKROSET, &ON) == -1)\n"
        "\t\t\t\t\t\t\tLOGERR(\"fix013: unable to keep %s read-only: %s\\n\", block_device.c_str(), strerror(errno));\n"
        "\t\t\t\t\t\tclose(lfd);\n"
        "\t\t\t\t\t}\n"
        "\t\t\t\t\tcontinue;\n"
        "\t\t\t\t}\n"
    )
    pm = pm.replace(old_head, new_head).replace(old_loop, new_loop)
    open(PM, "w").write(pm)
    changed.append("partitionmanager.cpp")

if not changed:
    print(f"{TAG}: already")
else:
    print(f"{TAG}: decryption support added ({len(changed)} items: {', '.join(changed[:6])}{' ...' if len(changed) > 6 else ''})")
