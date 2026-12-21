#!/bin/sh
set -eu
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
X=/root/usb-a17.uyqGXf
G=/var/tmp/gpu17-1221-fc-r5
H=$(mktemp -d /var/tmp/tu-bq.XXXXXX)
W=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work
export X G H
exec 8<"$X/build"; flock -n 8 || exit 21
exec 9<"$G"; flock -n 9 || exit 22
mkdir "$H/nd30"
cp "$W/sink.cpp" "$H/sink.cpp"
sed -n '/    int32_t format = HAL_PIXEL_FORMAT_RGBA_8888;/,/^    }$/p' "$W/sf/candidate/CompositionEngine/src/RenderSurface.cpp" |sed 's/if (std::holds_alternative<GpuVirtualDisplayId>.*{/if (candidate) {/' > "$H/choice.inc"
cat "$H/choice.inc"
unshare -m --net --propagation private --pid --fork --kill-child /bin/sh -eu -c '
 mount --bind "$X" "$X"
 mount -o bind,remount,ro "$X"
 mount --bind "$H" "$X/tmp"
 mount --bind "$G/nd30" "$X/tmp/nd30"
 mount -o bind,remount,ro "$X/tmp/nd30"
 mount -t proc -o nosuid,nodev,noexec proc "$X/proc"
 chroot "$X" /tmp/nd30/bin/clang --target=aarch64-linux-android36 --sysroot=/tmp/nd30/sysroot -fuse-ld=lld -std=c++17 -fno-rtti -fno-exceptions -nostdlib++ -O2 -Wall -Wextra -Werror -fPIC -fvisibility=hidden -shared -Wl,-z,max-page-size=16384,-z,now,-z,relro,--no-undefined,-soname,libsinktest.so /tmp/sink.cpp -landroid -llog -o /tmp/libsinktest.so
'
cp "$H/libsinktest.so" "$W/scan/"
sha256sum "$H/libsinktest.so"
