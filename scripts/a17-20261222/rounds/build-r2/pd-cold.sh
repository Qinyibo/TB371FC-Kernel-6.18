#!/bin/sh
set -eu
set -o pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin:/sbin:/usr/sbin
P=/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2
R=/mnt/e/TB371FC-Repair-1219
B=$(cat "$P/root.txt")
case "$B" in /root/ack-10a.??????) ;; *) exit 3;; esac
for f in /proc/[0-9]*/comm; do
 if read -r c < "$f" 2>/dev/null; then case "$c" in apk|ninja|make|clang*|soong_build) echo BUSY; exit 21;; esac; fi
done
test "$(df -Pk /root | tail -1 | awk '{print $4}')" -gt 32000000
tag=$(date -u +%Y%m%d-%H%M%S)
Z=$(mktemp -d /root/ack-10b.XXXXXX)
echo "$Z" > "$P/pd-dir-$tag.txt"
echo "BUILD-PD $tag $Z"
cd "$Z"
test -z "$(ls -A "$B/proc")"
cp -a "$B/bin" "$B/sbin" "$B/usr" "$B/lib" "$B/lib64" "$B/dev" "$B/clang-r596125" "$B/opt" "$B/var" .
mkdir tmp proc root etc build
(cd clang-r596125 && sha256sum -c SHA256SUMS > ../compiler-check)
cd build
cp -a "$B/build/src" .
cp "$B/build/defconfig" "$B/build/live.config" "$B/build/live.sha256" "$B/build/source-id.py" .
cp "$P/compile.sh" run.sh
d=drivers/usb/typec/tcpm
(
 cd src
 echo 'cc6d6a9cd8a4ca02227deec81485d5ed6ce678d721a06ed8c4d46c0326b7ef92  drivers/usb/typec/tcpm/tcpm.c' | sha256sum -c -
 # Original files validated independently before any patching.
 for p in "$R/round1/charge/"0010-* "$R/review-01a28ecc/"0011-* "$R/review-01a28ecc/"0012-* "$R/review-01a28ecc/"0013-* "$R/review-01a28ecc/"0014-* "$R/review-01a28ecc/"0015-* "$P/10A-after-0012.patch"; do
  tr -d '\r' < "$p" | patch --batch --fuzz=0 --forward -p1 --no-backup-if-mismatch
 done
 echo "87980b13d422e2a3c6b2ddd4ff78c469c60b6d50aeef8e714d932d6955c76080  $d/tcpm.c" | sha256sum -c -
 echo "c1e01a28e1b3d3baf115f754a35cd67864135ff8a909d2017bd99cdfa688f754  $d/qcom/qcom_pmic_typec_pdphy.c" | sha256sum -c -
 sha256sum "$d/qcom/qcom_pmic_typec_port.c"
)
exec 9>.compile-lock
flock -n 9
dest="$P/pd-cold-$tag"
mount -t proc -o nosuid,nodev,noexec proc "$Z/proc"
cleanup(){
 rc=$?
 trap - EXIT
 umount "$Z/proc" || rc=99
 echo "BUILD_EXIT=$rc" | tee "$dest.exit"
 tail -8 "$dest.log"
 exit "$rc"
}
trap cleanup EXIT
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$Z" /bin/sh /build/run.sh > "$dest.log" 2>&1
cmp out/Module.symvers "$B/build/ref0/Module.symvers"
cmp out/arch/arm64/boot/Image "$B/build/out/arch/arm64/boot/Image"
