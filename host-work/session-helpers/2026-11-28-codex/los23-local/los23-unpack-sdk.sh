#!/usr/bin/env bash
set -euo pipefail
base=/var/tmp/tb371fc-los23-local-20261128
inputs=${TB371FC_SESSION_ROOT:?set the WSL path to the test workspace}/work/los23-inputs
install -d "$base/sdk"
cd "$base/sdk"
printf '%s  %s\n' 216cc9bc4f4ade4a1b300b6d79e6907f07517d61d131b91dac2bad70854f901c "$inputs/sdk/ramdisk.img" | sha256sum -c -
"$base/tools/usr/bin/lz4" -dc "$inputs/sdk/ramdisk.img" > sdk-initramfs.cpio
cpio -it < sdk-initramfs.cpio > sdk-initramfs.list
cpio -i --quiet --no-absolute-filenames init ./init < sdk-initramfs.cpio
file init
sha256sum init
