#!/usr/bin/env bash
set -euo pipefail

out=${1:?supply an ext4 source cache directory}
mkdir -p "$out"
cd "$out"
archive=linux-6.12.114.tar.xz
checksum=7a8589912bd7a8adb07fed074283652cf482a35facef8954554654f0154b4af3
if [ ! -f "$archive" ]; then
    curl --fail --location --retry 3 --continue-at - --output "$archive.part" \
        "https://cdn.kernel.org/pub/linux/kernel/v6.x/$archive"
    printf '%s  %s\n' "$checksum" "$archive.part" | sha256sum -c -
    mv -- "$archive.part" "$archive"
fi
printf '%s  %s\n' "$checksum" "$archive" | sha256sum -c -
if [ ! -f linux-6.12.114/Makefile ]; then
    tar -xf "$archive"
fi
make --no-print-directory -s -C linux-6.12.114 kernelversion
