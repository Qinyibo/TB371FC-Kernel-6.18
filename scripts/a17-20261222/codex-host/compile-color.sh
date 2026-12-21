#!/bin/sh
set -eu
umask 077
export LC_ALL=C PATH=/usr/local/bin:/usr/bin:/bin:/sbin:/usr/sbin
X=/root/usb-a17.uyqGXf
H=/var/tmp/tu23-01a2965a-r6/color
G=/var/tmp/gpu17-1221-fc-r5
W="<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/probe"
U=/var/tmp/role47-01a293b9
export X H W G U
mkdir -p "$H/nd30"
exec 9<"$X/build"
exec 8<"$G"
exec 7<"$U/graph.lock"
flock -n 9 && flock -n 8 && flock -n 7 || exit 30
cp "$W"/color.comp "$W"/color.c "$W"/display.c "$W"/build.sh "$H/"
cp "$U/ubuntu/work/out/soong/.intermediates/external/deqp-deps/glslang/glslangValidator/linux_glibc_x86_64/glslangValidator" "$H/"
unshare -m --net --propagation private --pid --fork --kill-child /bin/sh -eu -c '
 mount --bind "$X" "$X"
 mount -o bind,remount,ro "$X"
 mount --bind "$H" "$X/tmp"
 mount --bind "$G/nd30" "$X/tmp/nd30"
 mount -o bind,remount,ro "$X/tmp/nd30"
 mount -t proc -o nosuid,nodev,noexec proc "$X/proc"
 chroot "$X" /bin/sh -ec "cd /tmp && ./glslangValidator -V -o color.h --vn color_spv color.comp && NDK=/tmp/nd30 sh ./build.sh"
'
readelf -lW "$H/libcolor.so" |grep LOAD
readelf -d "$H/libcolor.so" |grep NEEDED
cp "$H/libcolor.so" "$W/"
sha256sum "$W/libcolor.so"
