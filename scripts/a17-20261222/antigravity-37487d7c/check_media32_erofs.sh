#!/bin/sh
/root/erofs-utils-1.8.3/dump/dump.erofs /mnt/e/TB371FC-Recovered-20261217/system_a.img 2>&1 | head -n 35
python3 - <<'PY'
with open('/mnt/e/TB371FC-Recovered-20261217/system_a.img', 'rb') as f:
    f.seek(-4096, 2)
    t = f.read()
    print('size=', f.tell(), 'AVBf=', b'AVBf' in t, 'AVB0=', b'AVB0' in t, 'tail_nonzero=', any(t), 'last16=', t[-16:].hex())
PY
