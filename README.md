# OrangeFox for the Lenovo Tab M9 (TB310FU)

![OrangeFox](https://img.shields.io/badge/OrangeFox-fox__12.1-F57C00)
![Status](https://img.shields.io/badge/status-in_development-orange)
![Latest build](https://img.shields.io/badge/latest_build-2026--12--11_build22-green)
![License](https://img.shields.io/badge/license-Apache_2.0-blue)

Unofficial **OrangeFox Recovery** (branch `fox_12.1`) for the **Lenovo Tab M9, Wi-Fi (TB310FU,
board `t6100a_wifi`, MediaTek MT8786 / mt6768)**.

This repository is a *port kit*, not a finished device tree: numbered, idempotent fix scripts
(`overlay/fixNNN.py`) that turn the community TWRP tree
[killzsh/twrp_tb310fu](https://github.com/killzsh/twrp_tb310fu) (commit `d5efdc8`) into a
working OrangeFox tree inside an OrangeFox `fox_12.1` source checkout, plus the build scripts.
Every fix says in its header what was wrong (with the exact error) and why the change fixes it.
The list is in [docs/FIXES.md](docs/FIXES.md).

It is also the recovery for the unofficial LineageOS 24.2 build for this tablet:
[android_device_lenovo_tb310fu](https://github.com/loque036/android_device_lenovo_tb310fu) (in development).

> **Made by an AI.** The fix scripts, build scripts and docs in this repository were written by
> **Claude** (Anthropic's AI model, working through Claude Code). [@loque036](https://github.com/loque036)
> owns the project and the tablet, decides what to work on and tests every build on the device.
> Review it before you rely on it, as you would any other unofficial recovery.

## The device

| | |
|---|---|
| Model | Lenovo Tab M9 Wi-Fi, TB310FU (board `t6100a_wifi`) |
| SoC | MediaTek MT8786 (platform `mt6768`), 2× A75 + 6× A55, about 3 GB RAM |
| Screen | 800×1340, native portrait |
| Launched with | Android 12 (API 31); stock kernel 4.19.191 |
| Partitions | Virtual A/B with dynamic partitions (`super`, 8 GiB). **No recovery partition**: the recovery lives in the boot image (recovery-as-boot, header v2), so the same image also boots Android. Boot partition 32 MiB. |
| Encryption | FBE v2 + metadata encryption (`/metadata` is the `md_udc` partition); Microtrust "beanpod" TEE |

## Status

Latest release: **2026-12-11 build22 (run 22)**, tested on the tablet.

| | |
|---|---|
| Android boots from the image | ✅ (65–80 s) |
| OrangeFox UI, display, touch | ✅ |
| adb | ✅ |
| MTP | ✅ the tablet shows up as MTP + adb (`18d1:4ee2`); copying files from a PC not tested yet |
| Shell tools (`getprop`, `setprop`, ...) | ✅ |
| `/data` and internal storage | ✅ decrypts (metadata encryption + FBE v2, Microtrust TEE), tested without a screen lock; PIN, pattern and password not tested yet |
| Battery, brightness | ✅ |
| UI scale | ✅ smaller tablet scale since build20; menus scroll and the fonts page works (build22); back gesture works from the left edge only |
| Backup, restore, installing zips, sideload | not tested yet |

To fit the 32 MiB boot partition with decryption, builds from run11 on are English only, use the Roboto font, and UPX-pack three large tools (never `init`, `recovery` or `adbd`).

Full history: [CHANGELOG.md](CHANGELOG.md).

## Safety

- The recovery fstab ([overlay/fix004/recovery.fstab](overlay/fix004/recovery.fstab)) does **not**
  list `nvram`, `nvdata`, `nvcfg`, `protect1/2`, `persist`, `proinfo`, `seccfg`, `lk`, `preloader`,
  `frp`, `otp`, `para` or `misc`, so they never show up in the Wipe, Format, Backup or Restore menus.
  They hold calibration and identity data that stock firmware cannot recreate.
- The boot image keeps the **stock kernel command line** and the **stock `os_version` /
  `os_patch_level` (12.0.0 / 2025-03)**. Fake "anti-rollback" values (2099, 16.1.0) would make
  keymaster upgrade its keys when Android boots this image, and `/data` could become
  undecryptable after going back to a stock boot image.
- From fix013 on: before the TEE runs (it is needed for decryption), the critical partitions are
  made **read-only in the kernel**, and the TEE is not started unless that worked. TWRP normally
  clears the read-only flag on every block device; that is patched to keep them locked.

## Installing

Lenovo's bootloader ignores `fastboot boot`, so a build can only be tested by flashing it to the
boot partition. **Keep a copy of your current boot image** (from the Lenovo firmware package that
matches your tablet) to go back.

```
adb reboot bootloader
fastboot flash boot OrangeFox-R12.0-Unofficial-tb310fu.img
fastboot reboot
```

Android boots normally from this image. To enter OrangeFox: `adb reboot recovery`.

To go back: flash the stock `boot.img` the same way.

## Building

Inputs that are **not** in this repository (Lenovo's files, not ours to publish):

- `/w/ref/killzsh_twrp_tb310fu`: a checkout of killzsh/twrp_tb310fu at `d5efdc8`.
- `/w/firmware/S000909_250709/unpacked/{kernel,dtb}`: the stock kernel and dtb, unpacked with
  `unpack_bootimg.py` from `boot.img` in Lenovo's `TB310FU_S000909_250709_ROW` firmware.
- `/w/ref/stock-vendor-S000909/vendor`: a copy of the stock S000909 `vendor` partition (fix013
  and fix015 take the TEE services and a few libraries from it).

Then, in a Docker container (Ubuntu 22.04, JDK 11, with `pigz` installed for fix016) with the OrangeFox `fox_12.1` tree mounted at
`/src`, this repository at `/jobs/tb310fu` and an output folder at `/out`:

```
bash /jobs/tb310fu/scripts/tb310fu-ofox-build.sh
```

The script applies every fix (all are idempotent: a second run prints `(NNN): already`), builds
`adbd bootimage`, checks the result, puts the stock kernel command line back
(`overlay/fix009-repack.sh`) and writes the image, the installer zip and `SHA256SUMS` to `/out`.

## Credits

OrangeFox Recovery Project, TeamWin (TWRP), killzsh (TB310FU TWRP tree), SebaUbuntu (TWRP device
tree generator), LineageOS, AOSP. Lenovo for the stock kernel and vendor files.

## License

Apache License 2.0: see [LICENSE](LICENSE). This covers the scripts and docs in this repository.
The stock kernel in the built image is Lenovo's GPL-2.0 binary; the vendor files and TEE apps
it carries are Lenovo's and MediaTek's.
