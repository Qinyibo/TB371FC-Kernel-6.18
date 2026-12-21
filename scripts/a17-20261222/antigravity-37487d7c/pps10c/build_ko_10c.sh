#!/bin/sh
set -eu
set -o pipefail
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
N=/root/ack-10a.KE7rGK
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/pps10c
H=/var/tmp/pps10c-ko
if [ $# = 0 ]; then
    mkdir -p "$H"
    exec 9>>"$N/build/.compile-lock"
    flock -n 9 || exit 22
    A=$(mktemp -d "$H/k.XXXXXX")
    PNS=$(readlink /proc/self/ns/mnt); export A PNS N OUT
    mkdir "$A/upper" "$A/work" "$A/mnt"
    rc=0
    unshare -m --net --propagation private --pid --fork --kill-child /bin/sh "$0" private > "$OUT/modpost.log" 2>&1 || rc=$?
    tail -30 "$OUT/modpost.log"
    test -z "$(ls -A "$A/mnt")"
    rm -rf "$A"
    exit "$rc"
fi
test "$PNS" != "$(readlink /proc/self/ns/mnt)"
M=$A/mnt
mount -t overlay overlay -o "lowerdir=$N,upperdir=$A/upper,workdir=$A/work" "$M"
mount -t proc -o nosuid,nodev,noexec proc "$M/proc"
mkdir -p "$M/build/pps10c"
cp "$OUT/tb371fc_smb1396_pps.c" "$M/build/pps10c/"
printf 'obj-m += tb371fc_smb1396_pps.o\n' > "$M/build/pps10c/Makefile"
cat > "$M/build/build_pps.sh" <<'INSIDE'
#!/bin/sh
set -eu
export PATH=/clang-r596125/bin:/opt/host-check:/usr/bin:/bin
cd /build/src
make -C /build/src O=/build/out ARCH=arm64 LLVM=1 LLVM_IAS=1 CC=clang M=/build/pps10c modules
llvm-strip --strip-debug -o /build/pps10c/tb371fc_smb1396_pps.stripped.ko /build/pps10c/tb371fc_smb1396_pps.ko
modinfo /build/pps10c/tb371fc_smb1396_pps.ko 2>/dev/null || llvm-readelf -S /build/pps10c/tb371fc_smb1396_pps.ko | grep -E 'modinfo|versions'
llvm-readelf -n /build/pps10c/tb371fc_smb1396_pps.stripped.ko | grep 'Build ID:' || true
sha256sum /build/pps10c/tb371fc_smb1396_pps.ko /build/pps10c/tb371fc_smb1396_pps.stripped.ko
INSIDE
chmod +x "$M/build/build_pps.sh"
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$M" /bin/sh /build/build_pps.sh
cp "$M/build/pps10c/tb371fc_smb1396_pps.stripped.ko" "$OUT/tb371fc_smb1396_pps.p17.ko"
cp "$M/build/pps10c/tb371fc_smb1396_pps.ko" "$OUT/tb371fc_smb1396_pps.p17.unstripped.ko"
echo "PPS10C_MODPOST_OK"
