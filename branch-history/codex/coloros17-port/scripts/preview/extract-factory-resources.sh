#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 ]]; then
    echo "Usage: $0 FACTORY_ROOT DEST_WORK_DIR" >&2
    echo "FACTORY_ROOT must contain extracted vendor/, boot.img or vendor_boot.img, and recovery.img" >&2
    exit 2
fi

factory=$(cd -- "$1" && pwd)
dest=$(mkdir -p -- "$2" && cd -- "$2" && pwd)
mkbootimg=${MKBOOTIMG:-$dest/tools/mkbootimg}

command -v sha256sum >/dev/null || { echo "sha256sum is required" >&2; exit 1; }
command -v rsync >/dev/null || { echo "rsync is required" >&2; exit 1; }

mkdir -p "$dest/base-payload" "$dest/inputs" "$dest/vendor-pack/tree" "$dest/firmware"

if [[ -d "$factory/vendor" ]]; then
    rsync -aHAX --numeric-ids "$factory/vendor/" "$dest/vendor-pack/tree/"
else
    echo "Missing extracted vendor directory: $factory/vendor" >&2
    exit 1
fi

if [[ -f "$factory/boot.img" || -f "$factory/vendor_boot.img" ]]; then
    boot_image="$factory/boot.img"
    [[ -f "$boot_image" ]] || boot_image="$factory/vendor_boot.img"
    test -f "$mkbootimg/unpack_bootimg.py" || {
        echo "Place AOSP mkbootimg tools in $mkbootimg first" >&2
        exit 1
    }
    unpack="$dest/base-payload/unpacked-boot"
    rm -rf "$unpack"
    python3 "$mkbootimg/unpack_bootimg.py" --boot_img "$boot_image" --out "$unpack"
    if [[ -f "$unpack/ramdisk" ]]; then
        cp "$unpack/ramdisk" "$dest/base-payload/initramfs.cpio.gz"
    fi
fi

if [[ -f "$factory/recovery.img" ]]; then
    cp "$factory/recovery.img" "$dest/inputs/recovery-a-full-rollback.img"
fi

for source in "$factory/vendor/lib/firmware" "$factory/vendor/firmware" "$factory/firmware"; do
    if [[ -d "$source" ]]; then
        rsync -aHAX --numeric-ids "$source/" "$dest/firmware/"
    fi
done

(
    cd "$dest"
    find base-payload inputs vendor-pack/tree firmware -type f -print0 | sort -z | xargs -0 sha256sum > resource.sha256
)
printf 'Factory resources staged at %s\n' "$dest"
