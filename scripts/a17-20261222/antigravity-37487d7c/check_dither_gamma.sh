#!/usr/bin/env bash
set -euo pipefail
CUR="$(cat /var/tmp/kstack-37487d7c/current)"
echo "=== 1. dpu_encoder dither.asm check ==="
python3 - << 'PY'
import pathlib, re
cur = pathlib.Path('/var/tmp/kstack-37487d7c/current').read_text().strip()
for v in ('ab30', 'ab30_dither', 'ab30_dither_gc'):
    p = pathlib.Path(cur) / v / 'dither.asm'
    if not p.exists():
        print(v, 'NO dither.asm')
        continue
    lines = p.read_text().splitlines()
    hits = [(i+1, ln) for i, ln in enumerate(lines) if any(k in ln for k in ('#0xaa', '// =170', 'setup_dither', '_dpu_encoder_setup_dither', 'dpu_hw_pp_setup_dither', '0x154', '0x150', '0x158', '0x15c', '0x160', '0x164'))]
    print(f'--- {v}: {len(lines)} lines, {len(hits)} hits ---')
    for lnno, ln in hits[:40]:
        print(f'  {lnno}: {ln}')
    if len(hits) > 40:
        print(f'  ... ({len(hits)-40} more)')
print('=== Diff ab30_dither vs ab30_dither_gc dither.asm ===')
a = (pathlib.Path(cur) / 'ab30_dither' / 'dither.asm').read_text()
b = (pathlib.Path(cur) / 'ab30_dither_gc' / 'dither.asm').read_text()
print('identical:', a == b)
PY

echo "=== 2. Check context around #0xaa or dither call in ab30_dither/dither.asm ==="
grep -n -C 15 -E '#0xaa\b|setup_dither' "$CUR/ab30_dither/dither.asm" | head -n 90 || true

echo "=== 3. Check graph.log ==="
cat "$CUR/graph.log"

echo "=== 4. Check ab30_dither/dither.asm header ==="
head -n 25 "$CUR/ab30_dither/dither.asm"
echo "=== 5. Check HwcDisplay/GenericCompositionPlanner on WSL ==="
for d in /root /var/tmp /mnt/e/TB371FC-Repair-1219; do
  find "$d" -maxdepth 5 -name "GenericCompositionPlanner.cpp" 2>/dev/null || true
done
echo "=== 6. Check HwcDisplay.cpp InitHdrSupported / UseColorPipeline if found ==="
find /root /var/tmp /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6 -maxdepth 5 -name "HwcDisplay.cpp" 2>/dev/null | head -n 5 || true
echo "=== 7. Check k1/k2 dpu_hw_catalog AB30 in Image.gz (decompressed) ==="
python3 - << 'PY'
import gzip, pathlib
cur = pathlib.Path('/var/tmp/kstack-37487d7c/current').read_text().strip()
for v in ('ab30', 'ab30_dither', 'ab30_dither_gc'):
    p = pathlib.Path(cur) / v / 'Image.gz'
    if p.exists():
        raw = gzip.decompress(p.read_bytes())
        print(f'{v}: Image={len(raw)} B, AB30_count={raw.count(b"AB30")}, dither_str={b"dither_en" in raw or b"PP_DITHER" in raw}, gc_str={b"GC_LUT_SWAP" in raw or b"gc_en" in raw or b"dpu_setup_dspp_gc" in raw}')
PY
