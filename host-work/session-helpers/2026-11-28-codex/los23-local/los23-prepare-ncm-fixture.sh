#!/usr/bin/env bash
set -euo pipefail

input=$(realpath "${1:?supply the full CAPEX RAM transport directory}")
output=${2:?supply a new output directory on ext4}
(cd "$input"; sha256sum -c images.sha256)
mkdir -- "$output"
cd -- "$output"
python3 - <<'PY'
import hashlib
from pathlib import Path

for name in ("data", "system"):
    seed = f"TB371FC NCM fixture v1: {name}".encode()
    Path(f"{name}.raw").write_bytes(hashlib.shake_256(seed).digest(1024 * 1024))
PY
for name in data system; do
    gzip -n -1 -c "$name.raw" > "$name.gz"
done
ln -- "$input/vendor.raw" vendor.raw
ln -- "$input/vendor.gz" vendor.gz
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
