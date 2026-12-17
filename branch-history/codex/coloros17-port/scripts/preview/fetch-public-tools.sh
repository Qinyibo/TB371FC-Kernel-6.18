#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 1 ]]; then
    echo "Usage: $0 DEST_DIR" >&2
    exit 2
fi

dest=$(mkdir -p -- "$1" && cd -- "$1" && pwd)
clang_commit=af3fae2c8e67673c43217d0cf75dbf3f268de272
mkbootimg_commit=d2bb0af5ba6d3198a3e99529c97eda1be0b5a093
clang_archive="https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+archive/${clang_commit}/clang-r596125.tar.gz"

command -v curl >/dev/null || { echo "curl is required" >&2; exit 1; }
command -v sha256sum >/dev/null || { echo "sha256sum is required" >&2; exit 1; }

mkdir -p "$dest/toolchain/linux-x86/clang-r596125" "$dest/tools/mkbootimg"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

curl --fail --location --retry 4 --retry-delay 2 --continue-at - \
    "$clang_archive" -o "$tmp/clang-r596125.tar.gz"
tar -xzf "$tmp/clang-r596125.tar.gz" \
    -C "$dest/toolchain/linux-x86/clang-r596125"

mkbootimg_src="$tmp/mkbootimg"
git clone --filter=blob:none --no-checkout \
    https://android.googlesource.com/platform/system/tools/mkbootimg "$mkbootimg_src"
git -C "$mkbootimg_src" checkout --detach "$mkbootimg_commit"
git -C "$mkbootimg_src" archive --format=tar HEAD | tar -x -C "$dest/tools/mkbootimg"

cat > "$dest/public-tools.lock" <<EOF
clang source: $clang_archive
clang source commit: $clang_commit
mkbootimg source: https://android.googlesource.com/platform/system/tools/mkbootimg
mkbootimg revision: $(git -C "$mkbootimg_src" rev-parse HEAD)
EOF

echo "Public tools staged under $dest"
