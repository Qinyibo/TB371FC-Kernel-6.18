#!/usr/bin/env bash
set -euo pipefail
CUR="$(cat /var/tmp/kstack-37487d7c/current)"
python3 - << 'PY'
import pathlib, difflib
cur = pathlib.Path('/var/tmp/kstack-37487d7c/current').read_text().strip()
a = (pathlib.Path(cur) / 'ab30' / 'dither.asm').read_text().splitlines()
b = (pathlib.Path(cur) / 'ab30_dither' / 'dither.asm').read_text().splitlines()
# Strip leading offsets so only real instruction/symbol changes show!
import re
def norm(ln):
    return re.sub(r'^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+', '', re.sub(r'\+0x[0-9a-f]+', '+0xX', re.sub(r'\b0x[0-9a-f]{3,4}\b(?=\s*<)', '0xADDR', ln)))
na = [norm(x) for x in a]
nb = [norm(x) for x in b]
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, na, nb).get_opcodes():
    if tag != 'equal':
        print(f'=== {tag} ab30[{i1}:{i2}] -> ab30_dither[{j1}:{j2}] ===')
        for k in range(max(0, i1-5), min(len(a), i2+5)):
            print('  A:', k+1, a[k])
        print('  ---')
        for k in range(max(0, j1-5), min(len(b), j2+5)):
            print('  B:', k+1, b[k])
PY
