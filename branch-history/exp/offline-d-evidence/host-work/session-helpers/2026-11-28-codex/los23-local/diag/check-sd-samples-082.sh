#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
#
# Check that the built test-082 recovery carries the sd-samples rows for the
# *new* vendor image, in every initramfs layer that contains them.
#
# The Stage-1 ramdisk holds the payload; the sd-samples file the device reads
# lives at /tb371fc-sd-samples inside the Stage-2 initramfs.  Both layers are
# inspected so a stray copy cannot hide.
set -eu

img=${1:-/var/tmp/tb371fc-los23-local-20261128/local-test-082-diag/tb371fc-android16-firststage.img}
vendor_raw=${TB371FC_082_VENDOR_RAW:-/var/tmp/final-vendor.raw}
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

sha256_img=$(sha256sum "$img" | awk '{print $1}')
printf 'image        : %s\n' "$img"
printf 'image sha256 : %s\n' "$sha256_img"
printf 'image size   : %s\n' "$(stat -c %s "$img")"

python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$img" --out "$work/l1" >/dev/null
mkdir -p "$work/l1x" "$work/l2x"
( cd "$work/l1x" && gzip -dc "$work/l1/ramdisk" | cpio --quiet -id 2>/dev/null )
printf '\nstage-1 entries matching sd-samples:\n'
find "$work/l1x" -name '*sd-samples*' -print | sed 's/^/  /' || true

test -f "$work/l1x/payload/initramfs.cpio.gz" || { echo "FAIL: no stage-2 payload"; exit 1; }
( cd "$work/l2x" && gzip -dc "$work/l1x/payload/initramfs.cpio.gz" | cpio --quiet -id 2>/dev/null )
samples=$work/l2x/tb371fc-sd-samples
test -f "$samples" || { echo "FAIL: no /tb371fc-sd-samples in the stage-2 initramfs"; exit 1; }

printf '\nembedded sd-samples:\n'
sed 's/^/  /' "$samples"

python3 - "$samples" "$vendor_raw" <<'PY'
import hashlib
import sys
from pathlib import Path

samples, raw = Path(sys.argv[1]), Path(sys.argv[2])
size = raw.stat().st_size
block_size = 1 << 20
blocks = size // block_size
want = {}
with raw.open("rb") as fh:
    for index in (0, blocks // 2, blocks - 1):
        fh.seek(index * block_size)
        want[index] = hashlib.sha256(fh.read(block_size)).hexdigest()

rows = [line.split() for line in samples.read_text().splitlines() if line.strip()]
vendor = [row for row in rows if row[0] == "vendor"]
system = [row for row in rows if row[0] == "system"]
problems = []
if len(vendor) != 3:
    problems.append(f"expected three vendor rows, found {len(vendor)}")
if len(system) != 3:
    problems.append(f"expected three system rows, found {len(system)}")
for row in vendor:
    if int(row[1]) != size:
        problems.append(f"vendor size {row[1]} != {size}")
    index = int(row[2])
    if index not in want:
        problems.append(f"unexpected vendor block index {index}")
        continue
    ok = row[3] == want[index]
    print(f"{'PASS' if ok else 'FAIL'} vendor block {index} {want[index]}")
    if not ok:
        problems.append(f"vendor block {index} digest mismatch")
for row in system:
    if int(row[1]) != 2685145088:
        problems.append(f"system row changed: {row}")
if problems:
    print("\n".join(problems))
    sys.exit(1)
print("RESULT: PASS (three vendor rows match the new image, system rows untouched)")
PY
