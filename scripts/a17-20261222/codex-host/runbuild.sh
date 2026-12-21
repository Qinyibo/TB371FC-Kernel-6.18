#!/bin/sh
set -eu
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
U=/var/tmp/role47-01a293b9
L=$U/ubuntu
H=/var/tmp/tu23-01a2965a-r6
W=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work
E=/mnt/e/TB371FC-Repair-1219/live-01a293b9-r4/shade47/native-build
export U L H W E
mkdir -p "$H"
exec 8>>"$U/.build-lock"
flock -n 8 || exit 41
exec 9>>"$U/graph.lock"
flock -n 9 || exit 42
case "$1" in *[!A-Za-z0-9_-]*|"") exit 45;;esac
I=$H/in-$1
export I
mkdir -m755 "$I"
cp "$E/r5-ui-scope-3.patch" "$E/vendor-verified.sha256" "$I/"
cp "$W/driver.patch" "$I/"
cp "$W/sf.patch" "$I/"
cp "$W/sf-tests-only.patch" "$I/"
cp "$W/target.patch" "$I/"
cp "$W/isa-order.patch" "$W/tu03.patch" "$I/"
cp "$W/hwc-original.patch" "$W/hwc-full.patch" "$I/"
cp "$W/bitness.patch" "$W/regression.patch" "$W/soong.patch" "$I/"
if [ "$2" = asan ];then
    cp -r "$W/ack/gc" "$I/src"
    cp "$W/ack/mocks.py" "$W/ack/mocktest.c" "$I/"
    find "$I" -type d -exec chmod 755 {} +
fi
if [ "$2" = vintf ];then
    cp -r "$W/meta7" "$I/meta7"
    cp "/mnt/e/TB371FC-Repair-1219/TB371FC-Kernel-Evolution/aosp17/kernel/unified/check-c208-vintf.sh" "$I/"
    find "$I" -type d -exec chmod 755 {} +
fi
find "$I" -type f -exec chmod 644 {} +
echo $$ > "$H/owner.pid"
exec /bin/sh "$W/enter.sh" "$1" "$2"
