#!/usr/bin/env bash
set -euo pipefail
workspace=${TB371FC_SESSION_ROOT:?set the WSL path to the test workspace}
repo=$workspace/work/TB371FC-continue
base=/var/tmp/tb371fc-adreno-20261128-ubuntu
export PATH=/usr/lib/llvm-21/bin:$PATH
name=oem-bdf
stage=$base/wlan-$name
tools=$base/wlan-tools
elf=$repo/private-blobs/firmware/qca6390/bdwlan.elf
fw=$workspace/work/qca-fw-qmi
printf '%s  %s\n' 4e4cb97e7834b8840a328b70565de8996aeef9b6323226f70e90a567895c83ad "$elf" \
  8ab2a06422e3989012df423bb6a156fde2c3feb4cd5db4c5d3588f674dc872ff "$fw/amss.bin" \
  1921d25edb52f90a7a0acc7275861e14399f904d579aae9f7ab1c4d28533fad6 "$fw/m3.bin" | sha256sum -c -
stat -c 'OEM ELF length: %s' "$elf"
(( $(stat -c '%s' "$elf") <= 256 * 1024 ))
python3 "$repo/scripts/build-tb371fc-qca6390-runtime.py" "$base/m2-adreno" "$fw" "$stage" \
  --board-elf "$elf" bus=pci,qmi-chip-id=0,qmi-board-id=255
cd "$stage"
lib=test/wlan/lib
mkdir -p "$lib"
install -m 0755 /usr/aarch64-linux-gnu/lib/ld-linux-aarch64.so.1 "$lib"
cp -L -- /usr/aarch64-linux-gnu/lib/{libc.so.6,libm.so.6} "$lib/"
cp -L -- "$tools"/usr/lib/aarch64-linux-gnu/{libnl-3.so.200,libnl-genl-3.so.200} "$lib/"
install -m 0755 "$tools"/usr/sbin/iw test/wlan/iw
regdb=$tools/lib/firmware/regulatory.db
install -m 0644 "$regdb" lib/firmware/regulatory.db
install -m 0644 "$regdb.p7s" lib/firmware/regulatory.db.p7s
find lib test -type f -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
mv -- SHA256SUMS test/wlan/SHA256SUMS
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -cf - lib test |
    gzip -n -9 > "$base/wlan-$name.tar.gz"
sha256sum "$base/wlan-$name.tar.gz" lib/firmware/ath11k/QCA6390/hw2.0/board-2.bin
