#!/bin/bash
# Generate EROFS partition payloads and verify their signed hash trees offline.
set -euo pipefail

if [[ $# != 6 ]]; then
    echo "Usage: $0 AVBTOOL DEV_KEY LIBLP_JSON SYSTEM_IMG VENDOR_IMG NEW_OUTPUT" >&2
    exit 2
fi
avb=$(realpath -e -- "$1")
key=$(realpath -e -- "$2")
layout=$(realpath -e -- "$3")
system=$(realpath -e -- "$4")
vendor=$(realpath -e -- "$5")
out=$6

sizes=$(python3 - "$layout" "$system" "$vendor" <<'PY'
import json
from pathlib import Path
import sys

layout, system, vendor = map(Path, sys.argv[1:])
with layout.open() as f:
    metadata = json.load(f)
if not metadata["matching_metadata_backups"] or not metadata["slots"]:
    sys.exit("Need matching primary and backup logical partition metadata")
partitions = metadata["slots"][0]["partitions"]
for name, image in (("system_a", system), ("vendor_a", vendor)):
    with image.open("rb") as f:
        f.seek(1024)
        if f.read(4) != bytes.fromhex("e2e1f5e0"):
            sys.exit(f"{image}: EROFS magic missing")
    size = image.stat().st_size
    capacity = partitions[name]["bytes"]
    if not 0 < size < capacity or size % 4096 or capacity % 4096:
        sys.exit(f"{name}: invalid image length or capacity")
    print(capacity)
PY
)
read -r system_cap vendor_cap <<< "${sizes//$'\n'/ }"

mkdir -- "$out"
out=$(realpath -- "$out")
for name in system vendor; do
    if [[ $name = system ]]; then
        src=$system
        capacity=$system_cap
    else
        src=$vendor
        capacity=$vendor_cap
    fi
    maximum=$(python3 -B "$avb" add_hashtree_footer --partition_size "$capacity" \
        --hash_algorithm sha256 --do_not_generate_fec --calc_max_image_size)
    test "$(stat -c %s "$src")" -le "$maximum"
    cp --sparse=always -- "$src" "$out/$name.img"
    python3 -B "$avb" add_hashtree_footer --image "$out/$name.img" \
        --partition_name "$name" --partition_size "$capacity" --hash_algorithm sha256 \
        --do_not_generate_fec --do_not_append_vbmeta_image \
        --output_vbmeta_image "$out/$name-descriptor.img"
    test "$(stat -c %s "$out/$name.img")" -le "$capacity"
    cmp -n "$(stat -c %s "$src")" -- "$src" "$out/$name.img"
done

# The offline signer authenticates these two files. It does not replace the
# board's complete boot-chain metadata or demonstrate its trust policy.
python3 -B "$avb" make_vbmeta_image --output "$out/ufs-payload-check.img" \
    --algorithm SHA256_RSA4096 --key "$key" \
    --include_descriptors_from_image "$out/system-descriptor.img" \
    --include_descriptors_from_image "$out/vendor-descriptor.img"
python3 -B "$avb" verify_image --image "$out/ufs-payload-check.img" --key "$key" |
    tee "$out/verify.log"
(
    cd "$out"
    sha256sum system.img vendor.img system-descriptor.img vendor-descriptor.img \
        ufs-payload-check.img > SHA256SUMS
)
