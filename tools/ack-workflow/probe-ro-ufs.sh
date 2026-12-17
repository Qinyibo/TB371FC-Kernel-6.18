#!/bin/busybox sh
# Run in the ACK recovery with physical UFS already protected by the storage guard.
set -eu
set -o pipefail
bb=/bin/busybox
mount_path=/mnt/tb371fc-ufs
super=/dev/tb371fc-super
loop=/dev/loop0

report()
{
    printf '<6>TB371FC_NATIVE_UFS %s\n' "$*" > /dev/kmsg
}

fail()
{
    report "FAIL $*"
    exit 1
}

make_node()
{
    local number expected actual
    read -r number < "$1/dev" || fail "cannot read $1/dev"
    if [ ! -e "$2" ] && [ ! -L "$2" ]; then
        "$bb" mknod -m 0600 "$2" b "${number%:*}" "${number#*:}" ||
            fail "cannot create $2 ($number)"
    fi
    [ -b "$2" ] && [ ! -L "$2" ] || fail "$2 is not a direct block node"
    expected=$(printf '%x:%x' "${number%:*}" "${number#*:}")
    actual=$("$bb" stat -c '%t:%T' "$2") || fail "cannot stat $2"
    [ "$actual" = "$expected" ] || fail "$2 is $actual, expected $expected"
}

super_sys=
for entry in /sys/class/block/sd*; do
    if "$bb" grep -Fxq PARTNAME=super "$entry/uevent"; then
        [ -z "$super_sys" ] || fail "multiple super partitions: $super_sys and $entry"
        super_sys=$entry
    fi
done
[ -n "$super_sys" ] || fail 'no GPT partition named super'
[ "$("$bb" cat "$super_sys/ro")" = 1 ] || fail "$super_sys is not read-only"
make_node "$super_sys" "$super"
make_node /sys/class/block/loop0 "$loop"
"$bb" mkdir -p "$mount_path"

prefix=$("$bb" dd if="$super" bs=4096 count=512 2>/dev/null | "$bb" sha256sum) ||
    fail "cannot hash metadata from $super_sys"
[ "${prefix%% *}" = e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df ] ||
    fail "unexpected super metadata SHA-256 ${prefix%% *}"
report "super metadata verified; mapping only bounded read-only ranges"

while read -r partition offset length; do
    report "mapping $partition offset=$offset bytes=$length"
    /bin/tb371fc-ro-loop "$super" "$loop" "$offset" "$length" || fail "loop mapping for $partition"
    format=$("$bb" dd if="$loop" bs=4096 count=1 2>/dev/null |
        "$bb" od -An -tx1 -j1080 -N2 | "$bb" tr -d ' \n')
    if [ "$format" = 53ef ]; then
        fs=ext4
        options=ro,noload
    else
        format=$("$bb" dd if="$loop" bs=4096 count=1 2>/dev/null |
            "$bb" od -An -tx1 -j1024 -N4 | "$bb" tr -d ' \n')
        [ "$format" = e2e1f5e0 ] || fail "unrecognized filesystem on $partition ($format)"
        fs=erofs
        options=ro
    fi
    "$bb" mount -t "$fs" -o "$options" "$loop" "$mount_path" || fail "cannot mount $partition ($fs)"
    "$bb" awk -v p="$mount_path" -v fs="$fs" '
        $2 == p && $3 == fs && $4 ~ /^ro(,|$)/ { valid = 1 }
        END { exit !valid }
    ' /proc/mounts
    entries=$("$bb" ls -A1 "$mount_path" | "$bb" wc -l)
    test "$entries" -gt 0
    report "mounted $partition fs=$fs read_only=1 root_entries=$entries"
    "$bb" umount "$mount_path"
    "$bb" losetup -d "$loop"
done <<'PARTITIONS'
odm_a 1048576 15138816
product_a 16777216 16777216
system_a 33554432 9932111872
system_ext_a 9965666304 2013265920
vendor_a 11978932224 899739648
PARTITIONS

test "$("$bb" cat "$super_sys/ro")" = 1
report "PASS all five A-slot filesystems mounted and read from UFS"
