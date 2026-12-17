#!/bin/sh
f=/var/tmp/final-vendor.raw
if [ ! -f "$f" ]; then echo "missing $f"; exit 1; fi
sz=$(stat -c %s "$f")
bs=1048576
blocks=$((sz / bs))
echo "size=$sz blocks=$blocks"
for i in 0 $((blocks / 2)) $((blocks - 1)); do
    h=$(dd if="$f" bs=$bs skip=$i count=1 2>/dev/null | sha256sum | cut -d' ' -f1)
    echo "vendor $sz $i $h"
done
