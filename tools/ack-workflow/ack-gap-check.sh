#!/bin/sh
# What does the 094 initramfs actually carry, and what does the ACK tree have?
set -u
IMG=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-094-wdt-clamp/tb371fc-android16-firststage.img
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
OURSRC=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source

w=$(mktemp -d)
python3 -B /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py --boot_img "$IMG" --out "$w" >/dev/null 2>&1
cd "$w" && mkdir rd && cd rd && zcat ../ramdisk | cpio -id --quiet 2>/dev/null

echo "== stage-2 payload /initramfs.cpio.gz members that are .ko =="
if [ -f payload/initramfs.cpio.gz ]; then
    d2=$(mktemp -d)
    ( cd "$d2" && zcat "$w/rd/payload/initramfs.cpio.gz" | cpio -it 2>/dev/null | grep -E '\.(ko|so)$|/bin/|/init$' | head -20 )
    rm -rf "$d2"
fi

echo
echo "== kernel modules in payload =="
( cd "$w/rd" && zcat payload/initramfs.cpio.gz | cpio -it 2>/dev/null | grep -i '\.ko' )

echo
echo "== ACK source: our driver / board dts =="
ls -l "$ACKSRC/drivers/video/backlight/tb371fc-ktz8866.c" 2>&1
ls -l "$ACKSRC/drivers/video/backlight/ktz8866.c" 2>&1
ls "$ACKSRC/arch/arm64/boot/dts/qcom/" 2>/dev/null | grep -iE 'tb371fc|spinel' | head
echo "-- our tree for comparison --"
ls -l "$OURSRC/drivers/video/backlight/tb371fc-ktz8866.c" 2>&1

echo
echo "== vermagic =="
for f in "$ACKOUT/drivers/mmc/host/sdhci-msm.ko" "$ACKOUT/drivers/gpu/drm/panel/panel-novatek-nt36523.ko"; do
    printf '%s: ' "$(basename "$f")"
    strings "$f" 2>/dev/null | grep -m1 'vermagic' || echo '(none found)'
done
printf 'Image: '
strings "$ACKOUT/arch/arm64/boot/Image" 2>/dev/null | grep -m1 '6\.18\.65-tb371fc'

cd /
rm -rf "$w"
