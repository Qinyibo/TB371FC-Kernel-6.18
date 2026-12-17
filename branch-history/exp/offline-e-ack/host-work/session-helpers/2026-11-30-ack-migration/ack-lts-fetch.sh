#!/usr/bin/env bash
# Fetch the pinned ACK android17-6.18-lts tree (c22205f, 6.18.65) as a plain snapshot.
set -euo pipefail
dst=/var/tmp/tb371fc-ack17-lts-c22205f
mkdir -p "$dst"
cd "$dst"
if [ ! -s Makefile ]; then
    curl -fL --retry 3 --retry-delay 2 --max-time 2400 -o ack-lts-c22205f.tar.gz \
        https://codeload.github.com/aosp-mirror/kernel_common/tar.gz/c22205f6c5bc5c483d45ffd8d39340a505976a2a
    tar xzf ack-lts-c22205f.tar.gz --strip-components=1
    rm -f ack-lts-c22205f.tar.gz
fi
sed -n '1,6p' Makefile
du -sh "$dst"
