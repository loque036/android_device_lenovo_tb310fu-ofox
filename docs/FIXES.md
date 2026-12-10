# Fixes

Applied in order by `scripts/tb310fu-ofox-local.sh` on top of the OrangeFox `fox_12.1` tree. Each
script is idempotent and explains in its header what was wrong and why the change fixes it.

| Fix | What | Why (what went wrong) | First build |
|---|---|---|---|
| [001](../overlay/fix001.py) | Import killzsh/twrp_tb310fu (`d5efdc8`) as `device/lenovo/tb310fu`, codename `m9` → `tb310fu` | fox_12.1 has no TB310FU tree: `lunch twrp_tb310fu-eng` → "Cannot locate config makefile" | run01 |
| [002](../overlay/fix002.py) | Kernel and dtb from stock S000909 `boot.img` | The tree's kernel is from S000906; with recovery-as-boot it also boots Android, so it should match the S000909 vendor | run01 |
| [003](../overlay/fix003.py) | BoardConfig: boot 32 MiB, super 8 GiB, dtb offset, stock os_version/patch 12.0.0 / 2025-03 | Tree said 40 MiB boot and 8.5 GiB super; 2099 / 16.1.0 "anti-rollback" values would upgrade keymaster keys | run01 |
| [004](../overlay/fix004.py) | Safe `recovery.fstab` (no nvram, nvdata, nvcfg, protect1/2, persist, proinfo, seccfg, lk); slotselect on dtbo/vbmeta* | The stock fstab put calibration and identity partitions in the Wipe/Format/Restore menus | run01 |
| [005](../overlay/fix005.py) | OrangeFox block: virtual A/B, screen 1340 px, status bar 48 px, maintainer | Defaults are for 1080×1920 phones and non-A/B devices | run01 |
| [006](../overlay/fix006.py) | No extra languages, nano, ntfs-3g or bash | run01: "boot.img too large (41322496 > 33484800)"; the kernel only unpacks gzip ramdisks | run02 |
| [007](../overlay/fix007.py) | Drop vendor kernel modules and unused firmware (keep FT8201 touch firmware and the TEE apps) | Same size error; nothing in recovery loads them (about 3.2 MB gz) | run02 |
| [008](../overlay/fix008.py) | No `zip` binary | run02: "boot.img too large (33521664 > 33484800)", 36 KB over | run03 |
| [009](../overlay/fix009-repack.sh) | Post-build repack with the exact stock cmdline `bootopt=64S3,32N2,64N2 buildvariant=user` | run03 had `buildvariant=eng`; run04 had `twrpfastboot=1`, which makes first-stage init ignore lk's normal-boot flag, so the tablet always started recovery | run04 (corrected in run05) |
| [010](../overlay/fix010.py) | Remove 18 stock AOSP recovery files from the tree that overwrote the built ones | run04: recovery crash loop, "library librecovery_ui.so not found" | run05 |
| [011](../overlay/fix011.py) | Own `init.recovery.usb.rc` with FunctionFS MTP (`ffs.mtp`) | run05: "could not open MTP driver, errno: 2", and USB dropped entirely until MTP was switched off | run06 |
| [012](../overlay/fix012.py) | `toolbox` only from the recovery variant (build script checks it byte for byte) | run05: every toolbox applet failed, "invalid maskwords for gnu_hash"; two build steps wrote the file at the same time | run06 |
| [013](../overlay/fix013.py) | Decryption: crypto flags, stock beanpod TEE (teei_daemon, keymaster 4.1, gatekeeper 1.0), critical partitions locked read-only before the TEE starts, TWRP's block unlock patched to keep them locked | run06: `/data` does not mount (EINVAL), userdata uses metadata encryption + FBE v2 | run13 (not tested yet) |
| [014](../overlay/fix014.py) | Drop the unused ubsan runtime; OrangeFox extreme size reduction (extra fonts) | Room for decryption: run06 had only about 180 KB free | run13 (not tested yet) |
| [015](../overlay/fix015.py) | Add `libmtk_bsg.so` for the boot control HAL | Found by the new library check: the MTK boot HAL in the ramdisk could not load (slot switching, A/B zips) | run13 (not tested yet) |
| [016](../overlay/fix016.py) | Recovery ramdisk with zopfli-strength gzip (`pigz -11`), no libxml2/avbctl/unused vibrator and soft-keymaster libraries, no duplicate vendor HIDL interface libraries | run07: "boot.img too large (35119104 > 33484800)", TWRP's crypto stack added about 2.5 MB | run13 (not tested yet) |
| [017](../overlay/fix017.py) | No UPX packing of recovery executables (`FOX_COMPRESS_EXECUTABLES=0`); the build fails if any executable is UPX-packed | run09: fix014's extreme size reduction also UPX-packed 24 executables, including `init`, which in this recovery-as-boot image also starts Android | run13 (not tested yet) |
| [018](../overlay/fix018.py) | English only; Roboto instead of InterDisplay; recovery's `snapuserd` is a symlink to the identical first-stage copy; no libncurses; UPX only on `update_engine_sideload`, `magiskboot` and `fastbootd` (build checks the packed set) | run10 (no UPX): "boot.img too large (34891776 > 33484800)" | run13 (not tested yet) |
| [019](../overlay/fix019.py) | Decryption stack fixes: lock gate uses `toolbox setprop`; base framework VINTF manifest; gatekeeper impl + `ro.hardware.gatekeeper=beanpod`; `tb310fu-prepdecrypt.sh` gives keymaster Android's own OS version/patch before it starts (TrebleDroid GSI rule or the ROM's build.prop, never higher); SAR sensor firmware kept | run12 on the tablet: TEE never started ("toybox: Unknown command setprop"), keystore2 and gatekeeper crash-looped, then keymaster refused the key with -33 (recovery said 12 / 2025-03-05, Android's keymaster runs with 13 / 2025-03-01) | run13 (not tested yet) |
