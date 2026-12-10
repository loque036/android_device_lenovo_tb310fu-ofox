#!/usr/bin/env python3
# fix002: use the kernel + dtb from Lenovo stock S000909_250709 boot.img
#
# What was wrong: the imported tree ships prebuilt/kernel built "Wed Mar 19 23:12:51 CST 2025"
# (from S000906). With recovery-as-boot this kernel also boots Android, so it should match the
# firmware the tablet's vendor partition is on (S000909, "Wed Jul 9 13:50:10 CST 2025").
# Both are 4.19.191-ga4d7d0368cff (same source commit), so this is about staying on the
# matching vendor build, not about a crash.
# Input: /w/firmware/S000909_250709/unpacked/{kernel,dtb}, made by unpack_bootimg.py from the
# stock zip (the GPL kernel binary is not stored in this repo).
import hashlib, os, shutil, sys

TAG = "(002)"
UNP = "/w/firmware/S000909_250709/unpacked"
DST = "/src/device/lenovo/tb310fu/prebuilt"
EXPECT_VER = b"#1 SMP PREEMPT Wed Jul 9 13:50:10 CST 2025"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


pairs = [(os.path.join(UNP, "kernel"), os.path.join(DST, "kernel")),
         (os.path.join(UNP, "dtb"), os.path.join(DST, "dtb.img"))]
for s, d in pairs:
    if not os.path.isfile(s) or not os.path.isdir(DST):
        print(f"!!! PATCH FAILED: {TAG} missing {s if not os.path.isfile(s) else DST}")
        sys.exit(1)

import gzip
if EXPECT_VER not in gzip.decompress(open(pairs[0][0], "rb").read()):
    print(f"!!! PATCH FAILED: {TAG} stock kernel is not the S000909 build")
    sys.exit(1)

if all(os.path.isfile(d) and sha(s) == sha(d) for s, d in pairs):
    print(f"{TAG}: already")
    sys.exit(0)
for s, d in pairs:
    shutil.copyfile(s, d)
print(f"{TAG}: kernel + dtb replaced with stock S000909")
