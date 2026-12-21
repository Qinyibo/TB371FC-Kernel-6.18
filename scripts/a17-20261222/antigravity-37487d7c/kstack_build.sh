#!/bin/sh
set -eu
umask 077
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
N=/root/ack-net.A9YKhA
H=/var/tmp/kstack-37487d7c
L=/mnt/e/TB371FC-Repair-1219/live-01a293b9-r4
W=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/ack
REF=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work/kernel
GC=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/gc
S=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch
D=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/k-stack
DPU=drivers/gpu/drm/msm/disp/dpu1
export N H L W REF GC S D DPU
mkdir -p "$H"
exec 9>>"$N/build/.compile-lock"
flock -n 9 || exit 22
exec 8<"$H"
flock -n 8 || exit 23
for p in /proc/[0-9]*/comm; do
    if read -r name < "$p"; then
        case "$name" in ninja|make|clang*|ld.lld|soong_build|unshare|chroot|patch|pahole) echo "busy $name"; exit 24;; esac
    fi
done
cd "$N/build"
check_base() {
    sha256sum -c live.sha256
    sha256sum -c pre-attach/current.sha256
    (cd src; sha256sum -c "$W/base.sha256")
    echo "86b928932ac86223e830a8ac57049c21761bea6d7c950d38584b402b9c254e2c  src/$DPU/dpu_encoder.c
6a2ace8b86d98ec3d94e87588c8968d07000899678bfab8f7e18d32dbadb9a2e  out/$DPU/dpu_encoder.o
9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config
a0bea1e21f8a901c810757125b17d5db8099cf7eae686add4964d1a9ca88ac70  out/Module.symvers
835ece8aacf5a2f03c90a8597ae296ecf9b678ea78a657af8c2d1196cb1efd8b  out/arch/arm64/boot/Image.gz
43e26092665a367fd8cdf24ba3e2b3e9eb93c24294f28b784f8f9e031aee9d26  src/drivers/usb/typec/tcpm/tcpm.c" | sha256sum -c -
}
check_base
A=$(mktemp -d "$H/graph.XXXXXX")
PARENT=$(readlink /proc/self/ns/mnt)
export A PARENT
echo "$A" > "$H/current"
echo "GRAPH=$A"
mkdir "$A/upper" "$A/work" "$A/mnt"
rc=0
unshare -m --net --propagation private --pid --fork --kill-child /bin/sh "$S/kstack_graph.sh" > "$A/graph.log" 2>&1 || rc=$?
tail -25 "$A/graph.log"
test -z "$(ls -A "$A/mnt")"
check_base
echo "$rc" > "$A/rc"
test "$rc" = 0 || exit "$rc"
grep -x KSTACK_DONE "$A/graph.log"
rm -rf "$D"
mkdir -p "$D"
cp "$A/graph.log" "$A/rc" "$D/"
for t in ab30 ab30_dither ab30_dither_gc; do
    mkdir -p "$D/$t"
    cp "$A/$t/Image.gz" "$A/$t/tcpm.ko" "$A/$t/build-id" "$A/$t/kbuild.log" "$A/$t/catalog.txt" "$A/$t/Module.symvers" "$A/$t/.config" "$D/$t/"
done
echo KSTACK_EXPORTED
