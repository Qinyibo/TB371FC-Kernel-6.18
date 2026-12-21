#!/usr/bin/env bash
set -euo pipefail

BASE="/var/tmp/kstack-37487d7c"
CUR="$(cat "$BASE/current")"
echo "CURRENT=$CUR"
ls -la "$BASE" "$CUR"

echo "=== ab30_dither/dither.asm (dither setup) ==="
grep -n -C 25 -E "0xaa|PP_DITHER|dither_bitdepth|_dpu_encoder_setup_dither|pp_dither|0x170|0x174|0x178|0x17c|0x180|0x184|0x188" "$CUR/ab30_dither/dither.asm" 2>/dev/null | head -n 120 || true
echo "--- dither.asm stats ---"
wc -l "$CUR/ab30_dither/dither.asm" "$CUR/ab30_dither_gc/dither.asm" 2>/dev/null || true
ls -la "$CUR/ab30_dither/" "$CUR/ab30_dither_gc/"

echo "=== Check dpu_encoder_phys_vid / cmd / dpu_hw_pingpong dither in vmlinux/obj ==="
for variant in ab30_dither ab30_dither_gc; do
  echo "--- variant: $variant ---"
  if [ -f "$CUR/$variant/dither.asm" ]; then
    diff -u "$CUR/ab30_dither/dither.asm" "$CUR/$variant/dither.asm" | head -n 40 || true
  fi
  cat_o="$(find "$CUR/$variant" -name 'dpu_hw_catalog.o' 2>/dev/null | head -n 1 || true)"
  echo "catalog_o=$cat_o"
  if [ -n "$cat_o" ]; then
    grep -ao '03BA\|AB30' "$cat_o" | wc -l || true
    python3 -c "import sys; d=open(sys.argv[1],'rb').read(); print('AB30_le_count=', d.count(b'AB30'), '03BA_count=', d.count(b'03BA'))" "$cat_o"
  fi
done

echo "=== Check dpu_setup_dspp_gc full asm ==="
if [ -f "$CUR/ab30_dither_gc/gamma.asm" ]; then
  cat "$CUR/ab30_dither_gc/gamma.asm"
fi

echo "=== Check dpu_encoder dither symbols/disasm in built objects ==="
find "$CUR/ab30_dither" "$CUR/ab30_dither_gc" -maxdepth 4 \( -name '*.o' -o -name '*.ko' -o -name '*.asm' -o -name 'vmlinux*' -o -name 'Image*' \) 2>/dev/null | head -n 80

echo "=== Check tcpm.ko build id if present ==="
for f in $(find "$BASE" "$CUR" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6 -maxdepth 5 -name 'tcpm.ko' 2>/dev/null | head -n 10); do
  echo -n "$f: "
  readelf -n "$f" 2>/dev/null | awk '/Build ID/{print $3}' || true
done

echo "=== Check HwcDisplay/GenericCompositionPlanner in AOSP tree ==="
if [ -d /root/aosp-src/external/drm_hwcomposer ]; then
  grep -n -C 8 "InitHdrSupported\|UseColorPipeline" /root/aosp-src/external/drm_hwcomposer/hwc2_device/HwcDisplay.cpp /root/aosp-src/external/drm_hwcomposer/compositor/GenericCompositionPlanner.cpp 2>/dev/null || true
fi
