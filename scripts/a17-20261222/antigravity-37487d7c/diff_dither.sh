#!/usr/bin/env bash
set -euo pipefail
CUR="$(cat /var/tmp/kstack-37487d7c/current)"
echo "=== DIFF ab30 vs ab30_dither dither.asm ==="
python3 - << 'PY'
import pathlib, difflib
cur = pathlib.Path('/var/tmp/kstack-37487d7c/current').read_text().strip()
a = (pathlib.Path(cur) / 'ab30' / 'dither.asm').read_text().splitlines()
b = (pathlib.Path(cur) / 'ab30_dither' / 'dither.asm').read_text().splitlines()
# Compare ignoring offsets? First show raw unified diff capped
d = list(difflib.unified_diff(a, b, 'ab30', 'ab30_dither', n=20))
print(f'total diff lines: {len(d)}')
# Print hunks where opcode/mnemonic changed (not just address/reloc)
for i, ln in enumerate(d):
    if ln.startswith('@@') or ('\t' in ln and (ln.startswith('+') or ln.startswith('-'))):
        # check instruction part
        print(f'{i}: {ln}')
        if i > 250:
            print('... truncated ...')
            break
PY
echo "=== CHECK dpu_encoder_setup_dither / _dpu_encoder_virt_atomic_mode_set ==="
python3 - << 'PY'
import pathlib
cur = pathlib.Path('/var/tmp/kstack-37487d7c/current').read_text().strip()
b = (pathlib.Path(cur) / 'ab30_dither' / 'dither.asm').read_text().splitlines()
for i, ln in enumerate(b):
    if '0x6060606' in ln or '0x8080808' in ln or '0x606' in ln or '0x808' in ln or '0xaa' in ln or 'dither' in ln.lower() or '#0x18' in ln:
        if any(k in ln for k in ('mov', 'orr', 'str', 'cmp', 'dither', '0x154', '0xaa', '0x606', '0x808')):
            print(f'{i+1}: {ln}')
PY
echo "=== CHECK dpu_encoder.c & dpu_hw_pingpong.c source (in upper or base) ==="
find / -maxdepth 6 -name "dpu_hw_pingpong.c" 2>/dev/null | head -n 5 || true
echo "=== CHECK HwcDisplay / GenericCompositionPlanner on host/WSL ==="
ls -la /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/ /mnt/e/TB371FC-Repair-1219/live-1221-fc-r5/ 2>/dev/null | head -n 40 || true
