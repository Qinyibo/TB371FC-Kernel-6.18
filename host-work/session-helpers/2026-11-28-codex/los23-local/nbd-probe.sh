#!/usr/bin/env bash
set -uo pipefail
B=/var/tmp/tb371fc-los23-local-20261128
OUT=${1:-$B/nbd-probe}
mkdir -p "$OUT"
exec > >(tee "$OUT/probe.log") 2>&1

echo "== 082 run dir =="
ls -la "$B/local-test-082-diag" | head -30
echo "-- payload:"
ls -la "$B/local-test-082-diag/payload" 2>/dev/null

echo
echo "== kernel config: NBD / NCM / ECM =="
K="${K:-$B/kernel}"
for f in "$K/.config" "$K/kernel.config"; do
  [ -r "$f" ] || continue
  echo "-- $f"
  grep -E 'CONFIG_BLK_DEV_NBD=|CONFIG_BLK_DEV_NBD_LEGACY|CONFIG_USB_CONFIGFS_NCM|CONFIG_USB_CONFIGFS_ECM|CONFIG_USB_F_NCM|CONFIG_USB_F_ECM|CONFIG_USB_CONFIGFS=' "$f"
done
echo "-- kernel.sha256 / Image:"
ls -l "$K/Image" "$B/kernel.sha256" 2>/dev/null

echo
echo "== transport images =="
T=$B/minigbm-transport
ls -la "$T"/{system.raw,vendor.raw,data.raw} 2>/dev/null
echo "-- 082-diag-vendor archive:"
ls -l /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-082-diag-vendor/

echo
echo "== build helpers present =="
P=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-continue
for f in scripts/repack-tb371fc-kexec-ram.py scripts/build-tb371fc-r108-recovery-load-check.sh scripts/extract-tb371fc-qemu-inputs.py; do
  ls -l "$P/$f" 2>/dev/null || echo "MISSING $f"
done
ls -l /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg 2>/dev/null | head -3
ls -d /var/tmp/tb371fc-r108-kexec-recovery 2>/dev/null

echo
echo "== 082 init anchors =="
cd "$B/local-test-082-diag" || exit 1
if [ -r payload/initramfs.cpio.gz ]; then
  mkdir -p init-x && cd init-x && gzip -dc ../payload/initramfs.cpio.gz | cpio -id --quiet 2>/dev/null
  ls -l init | head
  grep -n 'TB371FC_ANDROID_IMAGE_READY\|losetup\|umount -l /tb371fc-images\|tb371fc-cdc-receive\|handoff' init | head -30
fi
