#!/bin/sh
set -eu
set -o pipefail
P=/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2
cd /root/ack-10a.KE7rGK/build
echo 'PACK_B07'
python3 -B - <<'PY'
import json
from pathlib import Path
v=Path('10B-verified.json')
q=json.loads(v.read_text())
assert q['base']=='07dc014ee2128d94dd22d134a6a328d190b008d01cd1f3728cc949ae768515da'
q['base']='5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0'
Path('10B07-verified.json').write_text(json.dumps(q,indent=2))
PY
cp 10B07-verified.json "$P/"
python3 -B "$P/boot_pack.py" --from-07 10B07-verified.json "$P/images/10B07-boot.img" 2>&1 | tee "$P/10B07-pack.log"
