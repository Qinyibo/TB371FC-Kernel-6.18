#!/bin/sh
set -eu
export PATH=/bin:/usr/bin:/sbin:/usr/sbin LC_ALL=C
R=/mnt/e/TB371FC-Repair-1219
P=$R/build-01a291a2-r2
Q=$R/native35-01a291a2-r3
N=/root/ack-net.A9YKhA
B=/root/ack-10a.KE7rGK
U=$R/TB371FC-Kernel-Evolution/aosp17/kernel/unified
cd "$N/build"
set -o pipefail
umask 077
for i in /proc/[0-9]*/comm; do
 if read -r a < "$i" 2>/dev/null; then case "$a" in apk|make|clang*|ninja|soong_build) echo BUSY;exit 15;; esac;fi
done
exec 9>.compile-lock
flock -n 9
tag=run-$(date -u +%H%M%S)
echo "BEGIN $tag"
sed '/^cmp live.config/,$d' network.sh > r3.sh
cat >> r3.sh <<'END'
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config' | sha256sum -c -
build drivers/gpu/drm/msm/disp/dpu1/dpu_kms.o drivers/firmware/qcom/qcom_scm.o
build Image.gz modules
sha256sum out/arch/arm64/boot/Image out/Module.symvers out/.config
END
mount -t proc -o nosuid,nodev,noexec proc "$N/proc"
cleanup(){
 rc=$?
 trap - EXIT
 umount "$N/proc" || rc=99
 echo "EXIT=$rc" | tee "$Q/$tag.exit"
 tail -9 "$Q/$tag.log"
 exit "$rc"
}
trap cleanup EXIT
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$N" /bin/sh /build/r3.sh > "$Q/$tag.log" 2>&1
