#!/bin/sh
set -eu
umask 077
U=/var/tmp/role47-01a293b9
L=$U/ubuntu
W=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/w08
H=/var/tmp/w8-vintf-01a2965a
D=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08
P=/mnt/e/TB371FC-Repair-1219/TB371FC-Kernel-Evolution/aosp17/kernel/unified
tag=$1
mkdir -p "$H"
exec 8>>"$U/.build-lock"
flock -n 8 || exit 41
exec 9>>"$U/graph.lock"
flock -n 9 || exit 42
I=$H/in-$tag
mkdir -m755 "$I"
cp -r "$W/../metaW08" "$I/meta7"
cp "$P/check-c208-vintf.sh" "$I/"
find "$I" -type d -exec chmod 755 {} +
find "$I" -type f -exec chmod 644 {} +
E=/mnt/e/TB371FC-Repair-1219/live-01a293b9-r4/shade47/native-build
export U L W H I E
echo $$ > "$H/owner.pid"
exec /bin/sh "$W/../enter.sh" "$tag" vintf
