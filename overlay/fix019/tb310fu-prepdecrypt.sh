#!/system/bin/sh
# fix019/fix021: give the TEE keymaster the same OS version / patch level Android gives it, before it starts.
#
# Keymaster binds keys to the OS version and patch level its HAL reads at start
# (ro.build.version.release / ro.build.version.security_patch, read by the stock beanpod
# libkeymaster4). If recovery reports LOWER values than Android, keymaster refuses the key
# (INVALID_KEY_BLOB, -33). If recovery reports HIGHER values, keymaster asks for a key upgrade and the
# upgraded key would no longer open in Android. So the values must be exactly Android's; when unsure
# they stay at the recovery defaults (12 / 2025-03, below any Android this tablet runs), which can
# only make decryption fail, never change a key.
# The beanpod TEE keeps the values from its first Configure until reboot, so this runs (as a oneshot
# service that waits for the system device) before the keymaster HAL starts (init.recovery.tee.rc
# waits for tb310fu.km.props=1).
#
# The values come from the installed system (fix021/fix022, see below). Android's beanpod keymaster
# reads, also on TrebleDroid GSIs: their rw-system.sh redirect to ro.keymaster.xxx.* only patches a
# fixed list of other vendors' keymaster libraries. run14 proved it: with the GSI-redirect values
# (13 / 2025-03-01) the TEE logged "key os patch level(202605) > os patch level(202503)", i.e. the key
# carries the GSI build.prop patch 2026-05-01.
# The system partition is only mounted read-only (ext4 noload: no journal replay) and unmounted again.

log() { echo "tb310fu-prepdecrypt: $*" > /dev/kmsg; }
done_() { /system/bin/toolbox setprop tb310fu.km.props 1; exit 0; }

slot=$(getprop ro.boot.slot_suffix)
SYS=/dev/block/mapper/system$slot
# OrangeFox may create the dynamic-partition devices after init's "on fs" (run13), so wait for it
i=0
while [ ! -b $SYS ] && [ $i -lt 300 ]; do sleep 0.2; i=$((i + 1)); done
log "$SYS present after $((i / 5)) s"
M=/tmp/tb310fu-sys
mkdir -p $M
ok=0
for t in 1 2 3 4 5 6; do
    if mount -t ext4 -o ro,noload $SYS $M 2>/dev/null || mount -o ro $SYS $M 2>/dev/null; then ok=1; break; fi
    sleep 0.5
done
if [ $ok = 0 ]; then
    log "cannot mount $SYS read-only: keeping recovery defaults"
    done_
fi
BP=$M/system/build.prop
[ -f $BP ] || BP=$M/build.prop
rel=""; spl=""; src="system build.prop"
if [ -f $BP ]; then
    rel=$(grep -m1 '^ro.build.version.release=' $BP | cut -d= -f2)
    spl=$(grep -m1 '^ro.build.version.security_patch=' $BP | cut -d= -f2)
    # fix022: on a TrebleDroid GSI, Android hands vendor keymaster the release from rw-system.sh
    # fixSPL (smallest com.android.build.system.os_version in vbmeta*, 13 here) but the real patch
    # level. run16 proved both halves: with 16 the TEE wanted to upgrade the key (release too high),
    # and with 13 / 2025-03-01 (run14) it said the key patch is 202605 = this build.prop patch.
    if [ -f $M/system/bin/rw-system.sh ] && grep -q "ro.keymaster.xxx.release" $M/system/bin/rw-system.sh; then
        vb=$(/system/bin/toybox strings -n 2 /dev/block/by-name/vbmeta* 2>/dev/null | grep -A1 com.android.build.system.os_version | grep -E "^[0-9]+$" | sort -n | head -n1)
        [ -n "$vb" ] && rel=$vb && src="TrebleDroid GSI (release from vbmeta, patch from build.prop)"
    fi
fi
umount $M 2>/dev/null || umount -l $M

case "$rel" in ''|*[!0-9.]*) rel="";; esac
case "$spl" in [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]) ;; *) spl="";; esac
if [ -z "$rel" ] || [ -z "$spl" ]; then
    log "release='$rel' patch='$spl' from system build.prop incomplete: keeping recovery defaults"
    done_
fi
/system/bin/resetprop ro.build.version.release "$rel"
/system/bin/resetprop ro.build.version.security_patch "$spl"
log "$src: keymaster gets release $(getprop ro.build.version.release), patch $(getprop ro.build.version.security_patch)"
done_
