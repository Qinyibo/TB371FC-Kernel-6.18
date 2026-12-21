#!/bin/sh
set -eu
umask 077
export LC_ALL=C PATH=/usr/local/bin:/usr/bin:/bin:/sbin:/usr/sbin
X=/root/usb-a17.uyqGXf
H=/var/tmp/tu23-01a2965a-r6/mixed
G=/var/tmp/gpu17-1221-fc-r5
W="<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/mixed"
U=/var/tmp/role47-01a293b9
export X H W G U
mkdir -p "$H/nd30"
exec 9<"$X/build"
exec 8<"$G"
exec 7<"$H"
flock -n 9 && flock -n 8 && flock -n 7 || exit 30
cp "$W"/color.comp "$W"/color.c "$W"/display.c "$W"/build.sh "$H/"
cmp "$H/color.comp" /var/tmp/tu23-01a2965a-r6/color/color.comp
cp /var/tmp/tu23-01a2965a-r6/color/color.h "$H/"
unshare -m --net --propagation private --pid --fork --kill-child /bin/sh -eu -c '
 mount --bind "$X" "$X"
 mount -o bind,remount,ro "$X"
 mount --bind "$H" "$X/tmp"
 mount --bind "$G/nd30" "$X/tmp/nd30"
 mount -o bind,remount,ro "$X/tmp/nd30"
 mount -t proc -o nosuid,nodev,noexec proc "$X/proc"
 chroot "$X" /bin/sh -ec "cd /tmp && NDK=/tmp/nd30 sh ./build.sh"
'
readelf -lW "$H/libcolor.so" |grep LOAD
readelf -d "$H/libcolor.so" |grep NEEDED
cp "$H/libcolor.so" "$W/"
sha256sum "$W/libcolor.so"
