#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 || $# -gt 3 || ( $# = 3 && $3 != --graphics-crash-log ) ]]; then
    echo "Usage: $0 vendor-graphics-v2.raw new-output-directory [--graphics-crash-log]" >&2
    exit 2
fi

baseline=$(realpath -e -- "$1")
tools=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
printf '%s  %s\n' ea088ba93f1425347368fd55592dfffb9f27313e989c75fbde92ad10f37868ea "$baseline" |
    sha256sum --check

mkdir -- "$2"
cd -- "$2"
mkdir before tree after
cleanup() {
    for dir in after before; do
        if mountpoint -q "$dir"; then umount "$dir"; fi
    done
}
trap cleanup EXIT
mount -t erofs -o loop,ro,nosuid,nodev,noexec "$baseline" before
cp -a before/. tree/

legacy_rc=etc/init/android.hardware.wifi@1.0-service.rc
legacy_vintf=etc/vintf/manifest/android.hardware.wifi@1.0-service.xml
supplicant=etc/init/android.hardware.wifi.supplicant-service.rc
beacon=etc/init/tb371fc-diag-beacon.rc
beacon_script=bin/los23-diag-beacon.sh
crash_log=bin/tb371fc-graphics-crash-log.sh
grep -Fx 'service vendor.wifi_hal_legacy /vendor/bin/hw/android.hardware.wifi@1.0-service' "tree/$legacy_rc"
printf '%s  %s\n' 5b785b5e6f63baab071ca757ec3e5bf0ee7a877186c17e2b36ce5bc63112756e "tree/$legacy_vintf" |
    sha256sum --check
rm -- "tree/$legacy_rc" "tree/$legacy_vintf"

# Import the directories with the supplicant service itself on RAM data.
test "$(grep -c '^on post-fs-data$' "tree/$supplicant")" = 1
sed '/^on post-fs-data$/a\    mkdir /data/vendor/wifi 0770 wifi wifi\n    mkdir /data/vendor/wifi/wpa 0770 wifi wifi\n    mkdir /data/vendor/wifi/wpa/sockets 0770 wifi wifi' \
    "before/$supplicant" > "tree/$supplicant"

if [[ ${3:-} = --graphics-crash-log ]]; then
    cp --preserve=all -- "tree/$beacon_script" "tree/$crash_log"
    cat "$tools/capture-graphics-crash.sh" > "tree/$crash_log"
    sh -n "tree/$crash_log"
    cat >> "tree/$beacon" <<'RC'

service tb371fc-graphics-crash-log /system/bin/sh /vendor/bin/tb371fc-graphics-crash-log.sh
    class core
    user root
    group root system shell log
    seclabel u:r:shell:s0
    disabled
    oneshot

on post-fs-data
    start tb371fc-graphics-crash-log
RC
fi

mkfs.erofs --quiet -zlz4 -T0 -U 37fcaa16-0000-0000-0000-000000000159 -L TB371FC_WLAN vendor-wlan.raw tree
fsck.erofs vendor-wlan.raw
mount -t erofs -o loop,ro,nosuid,nodev,noexec vendor-wlan.raw after
diff_status=0
LC_ALL=C diff -qr --no-dereference before after > tree-diff.txt || diff_status=$?
test "$diff_status" = 1
{
    printf 'Files before/%s and after/%s differ\n' "$supplicant" "$supplicant"
    printf 'Only in before/%s: %s\n' "${legacy_rc%/*}" "${legacy_rc##*/}"
    printf 'Only in before/%s: %s\n' "${legacy_vintf%/*}" "${legacy_vintf##*/}"
    if [[ ${3:-} = --graphics-crash-log ]]; then
        printf 'Files before/%s and after/%s differ\n' "$beacon" "$beacon"
        printf 'Only in after/%s: %s\n' "${crash_log%/*}" "${crash_log##*/}"
    fi
} | LC_ALL=C sort > expected-tree-diff.txt
LC_ALL=C sort tree-diff.txt | cmp expected-tree-diff.txt -
cmp "tree/$supplicant" "after/$supplicant"
getfattr --only-values -n security.selinux "before/$supplicant" > supplicant-label.before
getfattr --only-values -n security.selinux "after/$supplicant" > supplicant-label.after
cmp supplicant-label.before supplicant-label.after
if [[ ${3:-} = --graphics-crash-log ]]; then
    cmp "tree/$beacon" "after/$beacon"
    cmp "$tools/capture-graphics-crash.sh" "after/$crash_log"
    getfattr --only-values -n security.selinux "before/$beacon" > beacon-label.before
    getfattr --only-values -n security.selinux "after/$beacon" > beacon-label.after
    cmp beacon-label.before beacon-label.after
    getfattr --only-values -n security.selinux "before/$beacon_script" > crash-log-label.before
    getfattr --only-values -n security.selinux "after/$crash_log" > crash-log-label.after
    cmp crash-log-label.before crash-log-label.after
fi
sha256sum vendor-wlan.raw > vendor-wlan.sha256
