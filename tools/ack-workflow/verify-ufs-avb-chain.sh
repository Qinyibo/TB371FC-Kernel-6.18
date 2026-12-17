#!/bin/bash
# Exercise the intended vbmeta -> vbmeta_system chain on existing UFS payloads.
set -euo pipefail

if [[ $# != 3 ]]; then
    echo "Usage: $0 AVBTOOL DEV_KEY PAYLOAD_DIRECTORY" >&2
    exit 2
fi
avb=$(realpath -e -- "$1")
key=$(realpath -e -- "$2")
cd -- "$3"
sha256sum -c SHA256SUMS
for file in vbmeta_system.img ufs-chain-check.img ufs-chain-public.bin; do
    test ! -e "$file"
done
python3 -B "$avb" extract_public_key --key "$key" --output ufs-chain-public.bin
python3 -B "$avb" make_vbmeta_image --output vbmeta_system.img \
    --algorithm SHA256_RSA4096 --key "$key" --rollback_index_location 1 \
    --include_descriptors_from_image system-descriptor.img
python3 -B "$avb" make_vbmeta_image --output ufs-chain-check.img \
    --algorithm SHA256_RSA4096 --key "$key" --chain_partition vbmeta_system:1:ufs-chain-public.bin \
    --include_descriptors_from_image vendor-descriptor.img
python3 -B "$avb" verify_image --image ufs-chain-check.img --key "$key" \
    --follow_chain_partitions --expected_chain_partition vbmeta_system:1:ufs-chain-public.bin |
    tee verify-chain.log
sha256sum vbmeta_system.img ufs-chain-check.img ufs-chain-public.bin > chain.sha256
