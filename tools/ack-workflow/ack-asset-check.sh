#!/bin/bash
set -u
OUT=/var/tmp/ack-61865-build/out
echo "=== board.dtb (094 verified, 630e24f3) ktz8866 nodes ==="
DTB=/var/tmp/verify-094/rd/payload/board.dtb
ls -l "$DTB"; sha256sum "$DTB"
strings "$DTB" | grep -i -m5 'ktz8866' || echo "(no ktz8866 string in dtb)"
echo
echo "=== fdtget check ==="
fdtget -l "$DTB" /soc 2>/dev/null | grep -i -E 'ktz|backlight' || echo "(no /soc/backlight child)"
echo
echo "=== ACK modules we need ==="
for m in sdhci-msm panel-novatek-nt36523; do
  echo "--- $m ---"
  find "$OUT" -name "$m.ko" -printf '%p  %s\n' 2>/dev/null
  f=$(find "$OUT" -name "$m.ko" | head -1)
  [ -n "${f:-}" ] && strings "$f" | grep -m1 vermagic
done
echo
echo "=== ACK Image ==="
ls -l "$OUT/arch/arm64/boot/Image" 2>&1
sha256sum "$OUT/arch/arm64/boot/Image" 2>/dev/null
