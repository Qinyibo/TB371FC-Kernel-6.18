#!/usr/bin/env bash
# Offline only. No device access. Run in Linux/WSL with cpio, gzip and Python 3.
set -euo pipefail
[[ $# == 5 ]] || { echo "usage: bash rebuild-281.sh BOOT_276_NORMAL BOOT_277 GEN_INIT_CPIO UNPACK_BOOTIMG_PY OUTPUT"; exit 2; }
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
tools=$(cd "$here/.." && pwd)
persist=$(realpath -e "$1"); fast=$(realpath -e "$2"); gen=$(realpath -e "$3"); unpack=$(realpath -e "$4")
out=$(realpath -m "$5")
[[ ! -e "$out" ]] || { echo "output already exists"; exit 2; }
printf '%s  %s\n' bb415b608f478d9fbb6581c76ebe906f7eb88e9b87293b3eeee269971942394b "$persist" \
  36a4a8ac6adf77a2beaf16e58971b5ed1575501a9ec104ad2d1d76104cbf9e04 "$fast" | sha256sum --check
tool_sha=$(sha256sum "$gen")
if [[ ${tool_sha%% *} != 478f2bb480e47fa450d174c6b8a8953bcda767ce134fa55f729414984d7e0266 ]]; then
  echo "gen_init_cpio differs from original host; final boot SHA-256 is mandatory" >&2
fi
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
python3 -B "$unpack" --boot_img "$persist" --out "$work/persistent"
python3 -B "$unpack" --boot_img "$fast" --out "$work/fast"
for payload in kernel dtb; do cmp "$work/persistent/$payload" "$work/fast/$payload"; done
gzip -dc "$work/persistent/ramdisk" | cpio --quiet -i --to-stdout init > "$work/init.persistent"
python3 -B "$tools/nonblocking-cdc-init.py" "$work/init.persistent" "$work/init.combined" --bind-in-android
sh -n "$work/init.combined"
python3 -B "$tools/repack-initramfs.py" "$work/persistent/ramdisk" "$gen" "$work/ramdisk.gz" --replace "init=$work/init.combined"
gzip -dc "$work/ramdisk.gz" | cpio --quiet -i --to-stdout init | cmp - "$work/init.combined"
for path in fstab.tb371fc bin/tb371fc-android-guard bin/vendor-overlay.erofs; do
  gzip -dc "$work/persistent/ramdisk" | cpio --quiet -i --to-stdout "$path" > "$work/original"
  gzip -dc "$work/ramdisk.gz" | cpio --quiet -i --to-stdout "$path" | cmp - "$work/original"
done
python3 -B "$here/pack-with-ramdisk.py" "$fast" "$work/ramdisk.gz" "$work/boot.img"
printf '%s  %s\n' ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112 "$work/boot.img" | sha256sum --check
( set -o noclobber; cat "$work/boot.img" > "$out" )
printf '%s  %s\n' ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112 "$out" | sha256sum --check
