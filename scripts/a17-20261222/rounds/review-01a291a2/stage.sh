#!/bin/sh
set -eu
set -o pipefail
umask 077
R=/mnt/e/TB371FC-Repair-1219
V=$R/review-01a291a2
O=$R/review-01a28ecc
J=/root/usb22.RQStl4/root
for p in /proc/[0-9]*/comm; do
 if read -r name < "$p" 2>/dev/null; then case "$name" in make|apk|clang*|ninja|soong_build) echo BUSY; exit 13;; esac; fi
done
W=$(mktemp -d /root/usb-a17.XXXXXX)
echo "$W"
cd "$W"
echo "7dc06cfc05654c57f1ad02494ca8403d29a052c7fe689dfbef88fce2f1dbc366  $R/round1/ack-61865.tar.gz" | sha256sum -c -
echo "f25f10903df6bde410f9857280bdef72527a38deae84262ccd3cce53f2464e33  $O/usb22-inputs.tgz" | sha256sum -c -
cp -a "$J"/bin "$J"/sbin "$J"/usr "$J"/lib "$J"/lib64 "$J"/dev "$J"/clang-r596125 .
mkdir tmp proc root etc
(cd clang-r596125 && sha256sum -c SHA256SUMS > ../toolcheck)
tar -xzf "$O/usb22-inputs.tgz"
cd build
gzip -dc live.gz > live.config
sha256sum -c live.sha256
tar -xzf "$R/round1/ack-61865.tar.gz"
mv kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a src
cd src
sha256sum -c ../base.sha256
for p in "$V"/patches/ack-61865/0002* "$V"/patches/display/*.patch "$V"/patches/peripherals/*.patch "$V"/patches/ack-61865/0016*; do
 echo "$p"
 patch --batch --forward --fuzz=0 -p1 < "$p"
done
echo BOARD_OK
