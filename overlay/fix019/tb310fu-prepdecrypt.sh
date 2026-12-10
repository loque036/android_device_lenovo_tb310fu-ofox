#!/system/bin/sh
# fix019: give the TEE keymaster the same OS version / patch level Android gives it, before it starts.
#
# Keymaster binds keys to the OS version and patch level its HAL reads at start
# (ro.build.version.release / ro.build.version.security_patch, read by the stock beanpod
# libkeymaster4). If recovery reports LOWER values than Android, keymaster refuses the key
# (INVALID_KEY_BLOB, -33: what run12 got with 12 / 2025-03-05). If recovery reports HIGHER values,
# keymaster asks for a key upgrade and the upgraded key would no longer open in Android.
# So the values must be exactly Android's, and when unsure they stay at the recovery defaults
# (12 / 2025-03, never above Android's), which can only make decryption fail, never change a key.
# The beanpod TEE keeps the values from its first Configure until reboot, so this must run before
# the keymaster HAL starts (init.recovery.tee.rc waits for tb310fu.km.props=1).
#
#  - TrebleDroid/phh GSI (system/bin/rw-system.sh redirects these two props for vendor keymaster to
#    ro.keymaster.xxx.*): same rule as its fixSPL(): release = smallest
#    com.android.build.system.os_version in the vbmeta* partitions, patch = os_patch_level of the
#    current boot image header, as YYYY-MM-01.
#  - Any other ROM: the system's own build.prop values (what its keymaster reads).
# The system partition is only mounted read-only (ext4 noload: no journal replay) and unmounted again.

TB=/system/bin/toybox
log() { echo "tb310fu-prepdecrypt: $*" > /dev/kmsg; }
done_() { /system/bin/toolbox setprop tb310fu.km.props 1; exit 0; }

slot=$(getprop ro.boot.slot_suffix)
SYS=/dev/block/mapper/system$slot
M=/tmp/tb310fu-sys
mkdir -p $M
if ! mount -t ext4 -o ro,noload $SYS $M 2>/dev/null && ! mount -o ro $SYS $M 2>/dev/null; then
    log "cannot mount $SYS read-only: keeping recovery defaults"
    done_
fi
BP=$M/system/build.prop
[ -f $BP ] || BP=$M/build.prop

rel=""; spl=""; mode=""
if [ -f $M/system/bin/rw-system.sh ] && grep -q "ro.keymaster.xxx.release" $M/system/bin/rw-system.sh; then
    mode="TrebleDroid GSI"
    rel=$($TB strings -n 2 /dev/block/by-name/vbmeta* 2>/dev/null | grep -A1 com.android.build.system.os_version | grep -E '^[0-9]+$' | sort -n | head -n1)
    v=$($TB od -An -t u4 -j 44 -N 4 /dev/block/by-name/boot$slot 2>/dev/null | tr -d ' ')
    if [ -n "$v" ] && [ "$v" -gt 0 ]; then
        p=$((v & 2047)); y=$(((p >> 4) + 2000)); m=$((p & 15))
        [ $m -ge 1 ] && [ $m -le 12 ] && spl=$(printf "%04d-%02d-01" $y $m)
    fi
elif [ -f $BP ]; then
    mode="ROM build.prop"
    rel=$(grep -m1 '^ro.build.version.release=' $BP | cut -d= -f2)
    spl=$(grep -m1 '^ro.build.version.security_patch=' $BP | cut -d= -f2)
fi
umount $M 2>/dev/null || umount -l $M

case "$rel" in ''|*[!0-9.]*) rel="";; esac
case "$spl" in [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]) ;; *) spl="";; esac
if [ -z "$mode" ] || [ -z "$rel" ] || [ -z "$spl" ]; then
    log "mode='$mode' release='$rel' patch='$spl' incomplete: keeping recovery defaults"
    done_
fi
/system/bin/resetprop ro.build.version.release "$rel"
/system/bin/resetprop ro.build.version.security_patch "$spl"
log "$mode: keymaster gets release $(getprop ro.build.version.release), patch $(getprop ro.build.version.security_patch)"
done_
