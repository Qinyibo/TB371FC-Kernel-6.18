#!/usr/bin/env bash
# Build or restore the TB371FC ARM64 Gatekeeper helper.
set -euo pipefail

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 OUTPUT_DIR" >&2
    exit 2
fi

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
output_dir="$(mkdir -p "$1" && cd "$1" && pwd)"
source="$repo_root/tools/bringup-20261207/fingerprint-gatekeeper-rpmb/tb371fc_km64_hmac_init.c"
output="$output_dir/tb371fc_km64_hmac_init"
cc="${CC:-clang}"
target="${TARGET:-aarch64-linux-android21}"
sysroot="${ANDROID_SYSROOT:-}"

if [[ -n "$sysroot" && -f "$sysroot/usr/include/stdlib.h" ]]; then
    "$cc" --target="$target" --sysroot="$sysroot" -fPIE -pie \
        -Wl,--gc-sections -ffunction-sections -fdata-sections "$source" \
        -ldl -o "$output"
    echo "BUILT $output"
else
    prebuilt="${KM64_HMAC_INIT_PREBUILT:-$repo_root/artifacts/resource-recovery-20261212/supplement/runtime/tb371fc_km64_hmac_init}"
    test -s "$prebuilt" || {
        echo "Missing Android sysroot and prebuilt helper: $prebuilt" >&2
        exit 4
    }
    cp "$prebuilt" "$output"
    echo "RESTORED $output from $prebuilt"
fi

chmod 0755 "$output"
sha256sum "$output" | tee "$output_dir/USERSPACE-SHA256SUMS"
