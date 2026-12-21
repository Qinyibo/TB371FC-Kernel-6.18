#!/bin/sh
set -eu
set -o pipefail
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
N=/root/ack-10a.KE7rGK
W=<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/w08
R=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08
X=drivers/net/wireless/ath/ath11k
NAME=$1
case "$NAME" in *[!a-z0-9_-]*|'') exit 55;;esac
H=/var/tmp/w8-01a2965a
D=$R/$NAME
export N W R X NAME H D
if [ $# = 1 ];then
    mkdir -p "$H"
    exec 8>>/root/ack-net.A9YKhA/build/.compile-lock
    flock -n 8 || exit 21
    exec 9>>"$N/build/.compile-lock"
    flock -n 9 || exit 22
    for p in /proc/[0-9]*/comm;do
      if read -r name < "$p";then
        case "$name" in ninja|make|clang*|ld.lld|soong_build|unshare|chroot|patch|pahole) echo "busy $name";exit 24;;esac
      fi
    done
    mkdir "$D"
    A=$(mktemp -d "$H/g.XXXXXX")
    PNS=$(readlink /proc/self/ns/mnt);export A PNS
    echo "$A" > "$D/run"
    mkdir "$A/upper" "$A/work" "$A/mnt"
    (cd "$N/build"; sha256sum src/$X/core.c src/$X/wow.c out/$X/ath11k.ko out/Module.symvers out/.config out/arch/arm64/boot/Image.gz) > "$D/base.sha256"
    rc=0
    unshare -m --net --propagation private --pid --fork --kill-child /bin/sh "$W/build.sh" "$NAME" private > "$D/graph.log" 2>&1 || rc=$?
    tail -28 "$D/graph.log"
    test -z "$(ls -A "$A/mnt")"
    (cd "$N/build"; sha256sum -c "$D/base.sha256")
    echo "$rc" > "$D/rc"
    exit "$rc"
fi
test "$PNS" != "$(readlink /proc/self/ns/mnt)"
test "$$" = 1
M=$A/mnt
mount -t overlay overlay -o "lowerdir=$N,upperdir=$A/upper,workdir=$A/work" "$M"
mount -t proc -o nosuid,nodev,noexec proc "$M/proc"
cd "$M/build"
cmp src/$X/core.c "$W/base/src/$X/core.c"
cmp src/$X/wow.c "$W/base/$X/wow.c"
grep -q 'status->boottime_ns = ktime_get_boottime_ns()' src/$X/wmi.c
echo "c214b7dd12acfec39d8174894101cf713d322674349c0e29f1694202cbb5fd05  out/.config
bc481e5ebb8237c661d3434e7b78c9a7cb0ed5ff0e655383d8614c05c4a38112  out/Module.symvers" |sha256sum -c -
sed '/^if \[ ! -e out\/.config/,$d' compile.sh > wo-build.sh
cat >> wo-build.sh <<'INSIDE'
X=drivers/net/wireless/ath/ath11k
export PATH=/opt/host-check:$PATH
if [ "$1" != original ]; then
    build modules
fi
llvm-strip --strip-debug -o "/build/$1.ko" "out/$X/ath11k.ko"
llvm-strip --strip-debug -o "/build/pci.ko" "out/$X/ath11k_pci.ko"
llvm-readelf -n "$1.ko"|grep 'Build ID:'
sha256sum "$1.ko" pci.ko
INSIDE
run_build(){
    tag=$1
    echo phase "$tag" "$(date -u +%FT%TZ)"
    env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$M" /bin/sh /build/wo-build.sh "$tag" > "$D/$tag.log" 2>&1 || { rc=$?;tail -25 "$D/$tag.log";return "$rc"; }
    tail -4 "$D/$tag.log"
    cmp pci.ko "$W/base/ath11k_pci.ko"
    cmp out/.config "$N/build/out/.config"
    cmp out/arch/arm64/boot/Image.gz "$N/build/out/arch/arm64/boot/Image.gz"
    cp "$tag.ko" "$D/$tag.ko"
}
run_build original
cp "$W/0000-retain-wr01.patch" "$D/"
(cd src;patch --no-backup-if-mismatch -N -F0 -p1 < "$D/0000-retain-wr01.patch")
cmp src/$X/core.c "$W/new/$X/core.c"
touch src/$X/wow.c
run_build control
if cmp -s control.ko "$W/base/ath11k.ko";then echo WR01_EXACT;else echo CHECK_WR01;fi
case "$NAME" in control*) exit 0;;esac
cp "$W/0001-ath11k-wake.patch" "$D/"
delta(){
    (cd src;patch --no-backup-if-mismatch "$1" -F0 -p1 < "$D/0001-ath11k-wake.patch")
}
delta -N
cmp src/$X/wow.c "$W/new/$X/wow.c"
run_build candidate
! cmp -s control.ko candidate.ko
delta -R
cmp src/$X/wow.c "$W/base/$X/wow.c"
run_build reverse
cmp reverse.ko control.ko
delta -N
run_build repeat
cmp repeat.ko candidate.ko
echo REVERSED_AND_REPEATED
