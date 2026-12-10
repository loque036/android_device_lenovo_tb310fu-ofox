# Changelog

Every OrangeFox build that boots on the tablet (Lenovo Tab M9, TB310FU), newest first. Build
numbers are the build runs (run01, run02, ...); runs that did not boot are listed under the build
that fixed them.

## 2026-12-10, build 5 (run 05)

First build that boots. Image 33,298,432 bytes, 186,368 bytes free in the 32 MiB boot partition.

Tested on the tablet (flashed to `boot_a`):
- Android boots normally from the image (the LineageOS 23.2 GSI on the stock S000909 vendor).
- `adb reboot recovery` starts OrangeFox: display, touch and the UI work.

Known problems:
- MTP is on at boot and drops USB completely (adb too) until it is switched off in OrangeFox's
  menu.
- Shell tools (`getprop`, `setprop`, `start`, `stop`) fail: broken `toolbox`.
- `/data` does not mount: no decryption yet.

Not tested yet: backup and restore, installing zips, adb sideload.

How it got there:
- run01, run02: the image was too large for the 32 MiB boot partition (fix006, fix007, fix008).
- run03: built, but with `buildvariant=eng` in the kernel command line (fix009).
- run04 (flashed): Android never started, because `twrpfastboot=1` in the command line makes
  first-stage init ignore the bootloader's normal-boot flag, so the tablet always started
  recovery (fix009 corrected). The recovery itself crash-looped: stock AOSP recovery files in the
  device tree overwrote the built ones (fix010). The server user name was in the build
  fingerprint (the build script now regenerates `build.prop` and checks for it).

## Repository created

- README, license, fix list, build scripts.
