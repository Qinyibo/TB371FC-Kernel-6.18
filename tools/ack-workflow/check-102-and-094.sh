#!/usr/bin/env bash
set -u
B=/var/tmp/tb371fc-los23-local-20261128
echo "=== 102 payload DTB: status of display nodes ==="
D=$B/local-test-102-nodpu/payload/board.dtb
sha256sum "$D"
for n in "" /display-controller@ae01000 /dsi@ae94000 /phy@ae94400 /dsi@ae96000 /phy@ae96400; do
  s=$(fdtget -t s "$D" "/soc@0/display-subsystem@ae00000$n" status 2>/dev/null || echo '-')
  printf '%-30s %s\n' "${n:-<mdss>}" "$s"
done
echo
echo "=== same for the readback copy inside the flashed image ==="
python3 /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts/extract-tb371fc-qemu-inputs.py \
  "$B/local-test-102-nodpu/tb371fc-android16-firststage.img" /tmp/rb102 >/dev/null 2>&1 || true
if [ -f /tmp/rb102/board.dtb ]; then
  sha256sum /tmp/rb102/board.dtb
  fdtget -t s /tmp/rb102/board.dtb /soc@0/display-subsystem@ae00000/display-controller@ae01000 status
fi
echo
echo "=== 094 evidence: did the 6.18 kernel ever register DRM? ==="
K=/mnt/d/capture/test-094/kernel-kmsg.txt
for pat in drm card0 renderD msm_drm kgsl 'simple-framebuffer' vblank dsi; do
  n=$(grep -c -i "$pat" "$K" 2>/dev/null || echo 0)
  printf '%-18s %s\n' "$pat" "$n"
done
echo
echo "=== 096 evidence: same counts (no PHY bound) ==="
K2=/mnt/d/capture/test-096/kernel-kmsg.txt
for pat in drm card0 renderD msm_drm kgsl dsi; do
  n=$(grep -c -i "$pat" "$K2" 2>/dev/null || echo 0)
  printf '%-18s %s\n' "$pat" "$n"
done
