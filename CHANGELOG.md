# Changelog

Every OrangeFox build that boots on the tablet (Lenovo Tab M9, TB310FU), newest first. Build
numbers are the build runs (run01, run02, ...); runs that did not boot are listed under the build
that fixed them.

## 2026-12-11, build 22 (run 22)

Image 33,007,616 bytes, 477,184 bytes free in the 32 MiB boot partition.

- The lock screen unlocks again with a swipe up, and the swipe-up home gesture works (fix025).
- The battery icon is drawn at its own size: no stray half battery next to it (fix025).

Tested on the tablet (flashed to `boot_a`): Android boots; `/data` decrypts; battery icon checked
through a camera pointed at the tablet; unlock checked on build 21 with a simulated swipe (the
gesture code is the same in build 22). Build 21 also booted and decrypted, but still had the
battery icon bug.

Tested by hand (2026-12-12): unlocking with a finger swipe, scrolling in the menus that used to
be cut off, and the fonts page all work. The back gesture from the right edge still does nothing;
the left edge works (known issue, low priority).

Not tested yet: PIN, pattern or password unlock; backup, restore, zip installs, sideload.

## 2026-12-11, build 20 (run 20)

Image 33,007,616 bytes, 477,184 bytes free in the 32 MiB boot partition.

Tested on the tablet (flashed to `boot_a`, with the installed TrebleDroid GSI):
- Android boots normally from the image.
- `/data` decrypts with no screen lock (metadata encryption + FBE v2): keymaster gets release 13 and
  patch 2026-05-01 and accepts the key without asking for an upgrade; internal storage is readable
  in the file manager. The key files are unchanged.
- All critical partitions stay read-only in the kernel while the TEE runs.
- UI at the new scale (width 0.74, height 0.556); OrangeFox no longer waits minutes at the logo
  (boot HAL starts now that `/misc` is listed).

Not tested yet: unlocking with a PIN, pattern or password; the fonts page and the right-edge back
gesture (fix024); scrolling in the fixed menus (fix023); backup, restore, zip installs, sideload.

Found after release (fixed in fix025 for the next build): the lock screen cannot be unlocked by
swiping up, and the battery icon shows a stray half battery next to it.

Builds 12, 13, 14 and 16 also booted Android and are released as development builds: they show the
decryption work step by step but cannot decrypt `/data`. What was fixed after each:

- Decryption of `/data` (metadata encryption + FBE v2) with the stock Microtrust beanpod TEE:
  `teei_daemon`, keymaster 4.1 and gatekeeper 1.0 from the stock S000909 vendor (fix013).
- Before the TEE starts, the critical partitions (nvram, nvdata, nvcfg, protect1/2, persist,
  seccfg, proinfo, lk, preloader and a few Lenovo ones) are made read-only in the kernel, and the
  TEE only starts if that worked. TWRP's routine that clears the read-only flag on every block
  device is patched to keep them locked. Up to build 6 that routine left every partition writable.
- Room for it: the unused ubsan runtime is gone, and OrangeFox's extreme size reduction removes
  the extra fonts (the default font stays) (fix014).
- The MediaTek boot control HAL can load: `libmtk_bsg.so` was missing from the ramdisk (fix015).
  Slot switching and A/B zip installs depend on it.
- Everything fits again: run07 was 1.6 MB too large for the boot partition. The recovery ramdisk is
  now compressed with zopfli-strength gzip (still plain gzip, which the kernel needs), and libraries
  nothing links are left out (fix016). run08 stopped because the build refuses PATH tools; pigz is
  now called by its full path.
- No UPX-packed executables: OrangeFox's extreme size reduction also packed `init`, `recovery`,
  `adbd` and 21 other executables with UPX (run09). `init` in this image also starts Android, so
  this is switched off, and the build fails if a packed executable shows up (fix017).
- run11 fits (33,001,472 bytes, 483 KB free). The library check now only warns about `openaes`,
  which needs libopenaes but is never called: encrypted backups are compiled out of this TWRP.
- run12 on the tablet: Android boots from it (65 s); in OrangeFox all 20 critical partitions are
  read-only, and still read-only after OrangeFox's startup (the patched unlock keeps them). The TEE
  did not start (wrong setprop), keystore2 and gatekeeper crash-looped, and keymaster refused the
  key: it needs the same OS version and patch level Android gives it (13 / 2025-03-01 on this
  TrebleDroid GSI). A new step computes those exactly as Android does before keymaster starts
  (fix019). Tested by hand on run12: the TEE and keymaster come up; decryption itself not yet.
- run13 on the tablet: Android boots (70 s); in OrangeFox the lock, TEE, keymaster, gatekeeper and
  keystore2 all start by themselves now. The version step ran too early: OrangeFox creates the
  system device only later, so it kept the safe defaults and keymaster refused the key again. It
  now waits for that device (up to 60 s) before keymaster starts.
- UI (fix020, reported on run13): the theme was stretched 35% taller than its width scale
  (wrong `OF_SCREEN_H`), brightness used a 4050 maximum on a 255 backlight, battery was read from
  a health HAL that does not run in recovery, and the SAR proximity sensor showed up as five key
  devices. Scrolling is expected to come back with the scale fix; to be retested.
- run14 on the tablet: Android boots; in OrangeFox everything starts in order, but keymaster still
  refused the key. Its log named the reason: "key os patch level(202605) > os patch level(202503)".
  The GSI's keymaster redirect does not cover Lenovo's beanpod keymaster, so Android gives it the
  system build.prop values (16 / 2026-05-01). Recovery now uses exactly those (fix021). run15 (UI
  only) was stopped so run16 has both.
- run16 on the tablet: metadata decryption worked and /data mounted for the first time. Three things
  were left (fix022): keymaster wanted to upgrade the key, so the GSI gives it release 13 (from vbmeta)
  with the build.prop patch; the FBE keyring was missing; and the boot HAL needs /misc in the fstab,
  without which the /data mount waited forever. The key files on the tablet are unchanged (recovery
  never writes upgraded keys back) and Android still unlocks normally.
- run16 UI (user test): battery and brightness work; the UI is better but still very big, and some
  menus still do not scroll. fix023 makes text, icons and rows 75% of that size (full width kept).
  run17 was stopped right after it started so run18 has fix022 and fix023.
- More from the run16 test: the fonts page could not be left (a theme file broken by the build;
  fix024, plus a build check for broken theme files) and the right-edge back gesture did not work
  (edge zones widened; to be retested). Only Files and Settings scrolled: the other menus are
  fixed pages laid out for screens at least 1920 theme px tall, and fix020 gave this one 1809, so
  their lower part was cut off. fix023 makes it 2412. run18 was stopped so run19 has all of it;
  run19 then failed on the new theme check (too strict for OrangeFox's own XML), fixed for run20.
- To fit without that (run10 was still 1.4 MB too large): OrangeFox is English only, uses the
  Roboto font instead of InterDisplay, recovery's `snapuserd` points to the identical first-stage
  copy, and only three large tools are UPX-packed: `update_engine_sideload`, `magiskboot` and
  `fastbootd`. `init`, `recovery`, `adbd` and the linker are never packed (fix018).

## 2026-12-10, build 6 (run 06)

Image 33,300,480 bytes, 184,320 bytes free in the 32 MiB boot partition.

- MTP works together with adb: OrangeFox's own USB setup with FunctionFS MTP (fix011).
- Shell tools work again: `toolbox` is the recovery build, checked byte for byte (fix012).

Tested on the tablet (flashed to `boot_a`):
- Android boots normally from the image (65–80 s).
- OrangeFox: UI and touch; USB shows up as MTP + adb (`18d1:4ee2`); `getprop` works.

Not tested yet: copying files over MTP from a PC, backup and restore, installing zips, adb
sideload.

Known limits: `/data` does not mount (no decryption), so internal storage (`/sdcard`) is only a
folder in RAM and anything saved there is lost on reboot.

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
