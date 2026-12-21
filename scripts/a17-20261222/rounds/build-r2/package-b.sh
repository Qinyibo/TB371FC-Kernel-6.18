#!/bin/sh
set -eu
set -o pipefail
P=/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2
cd /root/ack-10a.KE7rGK/build
echo 'PACK_B'
python3 -B "$P/boot_pack.py" --from-10A 10B-verified.json "$P/images/10B-boot.img" 2>&1 | tee "$P/10B-pack.log"
