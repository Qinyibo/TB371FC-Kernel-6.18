#!/usr/bin/env bash
set -euo pipefail
baseline=$(realpath "$1")
vendor=$(realpath "$2")
out=$3
printf '%s  %s\n' b87183fc868efcbc9f1a5080cc9f8e76cc684a51baa28635fd660149079f0aa0 "$vendor" | sha256sum -c -
mkdir -- "$out"
cd -- "$out"
for entry in system.raw system.gz data.raw data.gz; do
    ln -- "$baseline/$entry" "$entry"
done
install -m 0444 "$vendor" vendor.raw
gzip -n -1 -c vendor.raw > vendor.gz
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
cat images.sha256
