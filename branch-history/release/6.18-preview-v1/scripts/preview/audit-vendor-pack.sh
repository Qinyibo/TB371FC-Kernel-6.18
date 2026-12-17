#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 ]]; then
    echo "Usage: $0 VENDOR_PACK_DIR OUTPUT_DIR" >&2
    exit 2
fi

vendor_pack=$(cd -- "$1" && pwd)
output=$(mkdir -p -- "$2" && cd -- "$2" && pwd)
manifest="$output/vendor-pack.files.sha256"
summary="$output/vendor-pack.summary.txt"

if ! find --version 2>/dev/null | grep -q 'GNU find'; then
    echo "This audit requires GNU find on Linux because the manifest records file sizes." >&2
    exit 1
fi

find "$vendor_pack" -type f -print0 | sort -z | xargs -0 sha256sum \
    | sed "s#  $vendor_pack/#  #" > "$manifest"

{
    printf 'source=%s\n' "$vendor_pack"
    printf 'generated_at=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
    printf 'file_count='; find "$vendor_pack" -type f | wc -l | tr -d ' '
    printf 'total_bytes='; find "$vendor_pack" -type f -printf '%s\n' | awk '{sum += $1} END {print sum + 0}'
    for subtree in tree readback; do
        printf '%s_file_count=' "$subtree"; find "$vendor_pack/$subtree" -type f 2>/dev/null | wc -l | tr -d ' '
        printf '%s_bytes=' "$subtree"; find "$vendor_pack/$subtree" -type f -printf '%s\n' 2>/dev/null | awk '{sum += $1} END {print sum + 0}'
    done
    printf 'source_like_count='; find "$vendor_pack" -type f \( -name '*.c' -o -name '*.h' -o -name '*.cc' -o -name '*.cpp' -o -name '*.mk' -o -name 'Android.bp' -o -name '*.rc' -o -name '*.xml' -o -name '*.cil' -o -name '*.te' \) | wc -l | tr -d ' '
    printf 'firmware_like_count='; find "$vendor_pack" -type f \( -path '*/firmware/*' -o -path '*/dsp/*' -o -path '*/bt_firmware/*' -o -name '*.elf' -o -name '*.mdt' -o -name '*.bin' -o -name '*.b??' \) | wc -l | tr -d ' '
    printf 'kernel_module_count='; find "$vendor_pack" -type f -name '*.ko' | wc -l | tr -d ' '
    printf '\nclassified_paths\n'
    find "$vendor_pack/tree" -type f | sed "s#^$vendor_pack/tree/##" | grep -Ei 'camera|audio|gatekeeper|finger|gralloc|composer|sensor|vintf|selinux|mixer|codec2|init' | sort -u || true
} > "$summary"

printf 'Wrote %s and %s\n' "$manifest" "$summary"
