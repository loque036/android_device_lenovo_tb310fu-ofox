#!/system/bin/sh
# fix013: make the tablet's critical partitions read-only in the kernel (BLKROSET) before the
# Microtrust TEE daemon starts. The TEE's file helper (libteei_daemon_vfs) can open raw proinfo and
# files on persist; with the block devices locked, any write attempt fails with EPERM.
# The TEE is only started if every partition in CORE exists and reads back as read-only
# (init.recovery.tee.rc waits for tb310fu.parts.locked=1).
# partitionmanager.cpp (fix013) keeps the same list locked when TWRP "unlocks" block devices.

TB=/system/bin/toybox
log() { echo "tb310fu-lock: $*" > /dev/kmsg; }

# must exist and lock, or the TEE does not start
CORE="nvram nvdata nvcfg protect1 protect2 persist seccfg proinfo lk_a lk_b"
# locked when present
EXTRA="frp otp sec1 lenovocust lenovolock lenovoraw tee_a tee_b"

ok=1
lock() {
    d="$1"; name="$2"; required="$3"
    if [ ! -b "$d" ]; then
        if [ "$required" = 1 ]; then log "$name: MISSING ($d)"; ok=0; else log "$name: not present"; fi
        return
    fi
    $TB blockdev --setro "$d"
    if [ "$($TB blockdev --getro "$d")" = "1" ]; then
        log "$name: read-only"
    else
        log "$name: LOCK FAILED"
        ok=0
    fi
}

for p in $CORE; do lock "/dev/block/by-name/$p" "$p" 1; done
for p in $EXTRA; do lock "/dev/block/by-name/$p" "$p" 0; done
# preloader lives in the eMMC boot areas (the preloader_a/b names are only symlinked later, in post-fs)
lock /dev/block/mmcblk0boot0 preloader_a 1
lock /dev/block/mmcblk0boot1 preloader_b 1

if [ "$ok" = 1 ]; then
    log "all critical partitions locked"
    /system/bin/toolbox setprop tb310fu.parts.locked 1
else
    log "NOT all partitions locked: the TEE will not be started"
    /system/bin/toolbox setprop tb310fu.parts.locked 0
fi
