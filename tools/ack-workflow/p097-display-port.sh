#!/bin/bash
# Port the TB371FC DSI PHY configuration and the TB371FC panel variant into the
# ACK tree, then rebuild the Image (DRM_MSM is built-in) and the panel module.
set -euo pipefail

OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/display-port-097.log
: > "$LOG"
exec >> "$LOG" 2>&1

echo "== 1. check the exact delta of the three PHY files =="
for f in drivers/gpu/drm/msm/dsi/phy/dsi_phy.c \
         drivers/gpu/drm/msm/dsi/phy/dsi_phy.h \
         drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c; do
    echo "--- $f ---"
    diff -u "$ACK/$f" "$OUR/$f" | grep -E '^[+-][^+-]' | head -20 || true
    n=$(diff -u "$ACK/$f" "$OUR/$f" | grep -cE '^[+-][^+-]' || true)
    echo "changed lines: $n"
done

echo
echo "== 2. copy the three PHY files (ours is a strict superset) =="
for f in drivers/gpu/drm/msm/dsi/phy/dsi_phy.c \
         drivers/gpu/drm/msm/dsi/phy/dsi_phy.h \
         drivers/gpu/drm/msm/dsi/phy/dsi_phy_7nm.c; do
    cp -v "$OUR/$f" "$ACK/$f"
done

echo
echo "== 3. copy the TB371FC panel driver (module) =="
cp -v "$OUR/drivers/gpu/drm/panel/panel-novatek-nt36523.c" "$ACK/drivers/gpu/drm/panel/"

echo
echo "== 4. rebuild Image (DRM_MSM is built-in) =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACK"
START=$(date +%s)
make O="$OUT" -j16 Image 2>&1 | tail -25
RC=${PIPESTATUS[0]}
END=$(date +%s)
echo "Image build rc=$RC elapsed=$((END-START))s"

echo
echo "== 5. verify new Image =="
ls -l "$OUT/arch/arm64/boot/Image"
sha256sum "$OUT/arch/arm64/boot/Image"
strings "$OUT/arch/arm64/boot/Image" > /tmp/p097-img.txt || true
grep -m1 'Linux version' /tmp/p097-img.txt || true
echo "-- board strings in Image --"
grep -c 'tb371fc-dsi-phy-7nm' /tmp/p097-img.txt || echo 0
grep -c 'tb371fc-tianma-nt36532' /tmp/p097-img.txt || echo 0

echo
echo "== 6. rebuild the panel module =="
make O="$OUT" -j16 drivers/gpu/drm/panel/ 2>&1 | tail -8
echo "dir build rc=${PIPESTATUS[0]}"
make O="$OUT" -j16 M=drivers/gpu/drm/panel modules 2>&1 | tail -8
echo "module link rc=${PIPESTATUS[0]}"
KO="$ACK/drivers/gpu/drm/panel/panel-novatek-nt36523.ko"
ls -l "$KO" 2>&1 || true
sha256sum "$KO" 2>/dev/null || true
strings "$KO" > /tmp/p097-ko.txt 2>/dev/null || true
grep -m1 vermagic /tmp/p097-ko.txt || true
grep -c 'tb371fc-tianma-nt36532' /tmp/p097-ko.txt || echo 0
echo DONE
