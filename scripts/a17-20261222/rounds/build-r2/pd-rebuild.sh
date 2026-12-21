#!/bin/sh
set -eu
set -o pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin:/sbin:/usr/sbin
P=/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2
R=/mnt/e/TB371FC-Repair-1219
B=$(cat "$P/root.txt")
Z=$(cat "$P/pd-dir-20261220-053325.txt")
test "$B" = /root/ack-10a.KE7rGK
test "$Z" = /root/ack-10b.C1aR0d
test -s "$P/pd-cold-20261220-053325.exit"
test "$(df -Pk /root | tail -1 | awk '{print $4}')" -gt 32000000
d=drivers/usb/typec/tcpm
for f in /proc/[0-9]*/comm; do
 if read -r c < "$f" 2>/dev/null; then case "$c" in apk|ninja|make|clang*|soong_build) echo BUSY; exit 21;; esac; fi
done
tag=$(date -u +%Y%m%d-%H%M%S)
Y=$(mktemp -d /root/ack-10b-check.XXXXXX)
echo "$Y" > "$P/pd-other-$tag.txt"
echo "PD-JOB $tag $Y"
snap="$P/pd2-$tag"
cd "$Y"
test -z "$(ls -A "$B/proc")" && test -z "$(ls -A "$Z/proc")"
cp -a "$B/bin" "$B/sbin" "$B/usr" "$B/lib" "$B/lib64" "$B/dev" "$B/clang-r596125" "$B/opt" "$B/var" .
mkdir tmp proc root etc build
cp -a "$B/build/src" "$B/build/out" "$B/build/live.config" "$B/build/live.sha256" build/
(
 cd build/src
 for p in "$R/round1/charge/"0010-* "$R"/review-01a28ecc/0011-* "$R"/review-01a28ecc/0012-* "$R"/review-01a28ecc/0013-* "$R"/review-01a28ecc/0014-* "$R"/review-01a28ecc/0015-* "$P/10A-after-0012.patch"; do
  tr -d '\r' < "$p" | patch --batch --fuzz=0 --forward -p1 --no-backup-if-mismatch
 done
)
cmp "$Y/build/src/$d/tcpm.c" "$Z/build/src/$d/tcpm.c"
diff -qr "$Y/build/src/$d/qcom" "$Z/build/src/$d/qcom"
mkdir "$Z/build/v15-ref"
cp "$Z/build/src/$d/tcpm.c" "$Z/build/out/$d/tcpm.ko" "$Z/build/out/$d/qcom/qcom_pmic_tcpm.ko" "$Z/build/v15-ref/"
run(){
 base=$1
 label=$2
 cd "$base/build"
 (cd src && patch -p1 --batch --fuzz=0 --forward < "$P/10B-after-0014.patch")
 echo "afbeaa784bc09ea98ffb007c50addceb6d199b30b19f543a9f905aa230e59c08  src/$d/tcpm.c" | sha256sum -c -
 echo "815c557357c9b828d3ea453db042e6eb414899f0d9909ac783a49d5bb4aa8853  src/$d/qcom/qcom_pmic_typec_port.c" | sha256sum -c -
 (cd src && patch -p1 --batch --fuzz=0 --forward < "$P/10B-verify-aicl.patch")
 echo "9197fb6ed8ee76106f74127ba6e0beb2a9f8869a6f074025dde8085dff362825  src/$d/qcom/qcom_pmic_typec_port.c" | sha256sum -c -
 echo "7af9521375bc76045a77aae5eb60ddd0f26a152f77a35a254109006d94f93220  src/$d/qcom/qcom_pmic_typec_pdphy.c" | sha256sum -c -
 echo "f034a43f3c9c4312ba8e80090695c7adc69dc5f3adbcca0c6f052b89e24cc56e  src/$d/qcom/qcom_pmic_typec.h" | sha256sum -c -
 cp -a "src/$d/qcom" pd-pmic
 cp "$P/target.sh" pd-oot.sh
 sed '/^if \[ ! -e out\/.config/,$d' "$P/compile.sh" > pd.sh
 cat >> pd.sh <<'SCRIPT'
cmp out/.config live.config
python3 -B /build/source-id.py src > pd-source.id
build modules
cmp out/.config live.config
llvm-strip --strip-debug -o tcpm.ko out/drivers/usb/typec/tcpm/tcpm.ko
/bin/sh /build/pd-oot.sh pd-pmic
sha256sum tcpm.ko out/Module.symvers out/drivers/usb/typec/tcpm/tcpm.ko
SCRIPT
 cp "$P/../TB371FC-Kernel-Evolution/aosp17/kernel/unified/source-id.py" source-id.py
 mount -t proc -o nosuid,nodev,noexec proc "$base/proc"
 trap 'umount "$base/proc"' EXIT
 env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$base" /bin/sh /build/pd.sh > "$snap-$label.log" 2>&1 || { tail -10 "$snap-$label.log";exit 2; }
 umount "$base/proc"
 trap - EXIT
 cmp out/Module.symvers "$B/build/out/Module.symvers"
 tail -6 "$snap-$label.log"
}
run "$Z" cold
run "$Y" cross
cmp "$Y/build/pd-source.id" "$Z/build/pd-source.id"
for n in "$d/tcpm.ko" "$d/qcom/qcom_pmic_tcpm.ko"; do cmp "$Y/build/out/$n" "$Z/build/out/$n"; done
cmp "$Y/build/tcpm.ko" "$Z/build/tcpm.ko"
cmp "$Y/build/pd-pmic/qcom_pmic_tcpm.ko.staged" "$Z/build/pd-pmic/qcom_pmic_tcpm.ko.staged"
echo 'PASS 10B dual build' | tee "$snap.exit"
