#!/bin/sh
set -eu
set -o pipefail
umask 077
export PATH=/usr/bin:/bin:/sbin:/usr/sbin LC_ALL=C
R=/mnt/e/TB371FC-Repair-1219
V=$R/review-01a291a2
P=$R/build-01a291a2-r2
U=$R/TB371FC-Kernel-Evolution/aosp17/kernel/unified
T=/root/usb-a17.uyqGXf
for f in /proc/[0-9]*/comm; do
 if read -r c < "$f" 2>/dev/null; then case "$c" in apk|ninja|make|clang*|soong_build) echo BUSY; exit 21;; esac; fi
done
test ! -e "$P/root.txt"
test "$(df -Pk /root | tail -1 | awk '{print $4}')" -gt 40000000
B=$(mktemp -d /root/ack-10a.XXXXXX)
echo "$B" > "$P/root.txt"
echo "STAGE $B"
cd "$B"
test -z "$(ls -A "$T/proc")"
cp -a "$T/bin" "$T/sbin" "$T/usr" "$T/lib" "$T/lib64" "$T/dev" "$T/clang-r596125" .
mkdir tmp proc etc root build
(cd clang-r596125 && sha256sum -c SHA256SUMS > ../toolcheck)
test "$(chroot "$B" /usr/bin/pahole --version)" = v1.22
F=var/tmp/tb371fc-sync-full-build/fw-embedded
mkdir -p "$F"
cp -a "$P/firmware-verified/." "$F/"
(cd "$F" && tr -d '\r' < "$U/../config-audit/firmware.sha256" | sha256sum -c -)
echo "7dc06cfc05654c57f1ad02494ca8403d29a052c7fe689dfbef88fce2f1dbc366  $R/round1/ack-61865.tar.gz" | sha256sum -c -
cd build
cp "$T/build/live.config" live.config
cp "$T/build/live.sha256" live.sha256
sha256sum -c live.sha256
cp -a "$P/board" patches-src
cp -a "$P/venus/patches/ack-61865" venus
cp "$U/source-id.py" source-id.py
cp "$U/../config-audit/firmware.sha256" .
cp "$U/tb371fc_defconfig" defconfig
sed -i 's/\r$//' source-id.py defconfig
tar -xzf "$R/round1/ack-61865.tar.gz"
mv kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a src
echo 'UNPACKED'
