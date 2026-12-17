#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$SCRIPT_DIR/../.." && pwd)"

HEX_COMMIT="3702396f3ef64a9e56af3aabc4d926f7007dd7ea"
SRC_DIR="${HEXAGONRPC_SRC:-/var/tmp/tb371fc-hexagonrpc-src}"
WORK_SRC="${HEXAGONRPC_WORK:-/var/tmp/tb371fc-hexagonrpc-build}"
KERNEL_SRC="${KERNEL_SRC:-/var/tmp/tb371fc-sync-full-build/src}"
OUT_BIN="${1:-${OUT_BIN:-/var/tmp/tb371fc-hexagonrpc-prod/hexagonrpcd-bin}}"
CC_BIN="${CC_BIN:-aarch64-linux-gnu-gcc}"
STRIP_BIN="${STRIP_BIN:-aarch64-linux-gnu-strip}"

if [ ! -d "$SRC_DIR/.git" ]; then
    echo "Cloning linux-msm/hexagonrpc ($HEX_COMMIT) into $SRC_DIR..."
    git clone https://github.com/linux-msm/hexagonrpc.git "$SRC_DIR"
    git -C "$SRC_DIR" checkout -q "$HEX_COMMIT"
fi

if ! command -v "$CC_BIN" >/dev/null 2>&1; then
    echo "ERROR: Missing cross-compiler $CC_BIN" >&2
    exit 1
fi

UAPI_INC=""
if [ -f "$KERNEL_SRC/include/uapi/misc/fastrpc.h" ]; then
    UAPI_INC="-I$KERNEL_SRC/include/uapi"
elif [ -d /usr/aarch64-linux-gnu/include/misc ] && [ -f /usr/aarch64-linux-gnu/include/misc/fastrpc.h ]; then
    UAPI_INC=""
elif [ -f /usr/include/misc/fastrpc.h ]; then
    UAPI_INC="-I/usr/include"
else
    echo "ERROR: Missing Linux UAPI misc/fastrpc.h (set KERNEL_SRC=/path/to/kernel-src)" >&2
    exit 1
fi

rm -rf "$WORK_SRC"
mkdir -p "$(dirname "$OUT_BIN")"
cp -a "$SRC_DIR" "$WORK_SRC"
cd "$WORK_SRC"

# Normalize line endings on a clean temporary copy so patches apply on Windows/WSL seamlessly
python3 - <<'PY'
import pathlib
for p in pathlib.Path('.').rglob('*'):
    if p.is_file() and '.git' not in p.parts:
        b = p.read_bytes()
        if b'\r\n' in b:
            p.write_bytes(b.replace(b'\r\n', b'\n'))
PY

for p in \
    "$REPO/patches/sensors/0001-hexagonrpcd-map-full-persist-sensors-registry-dir.patch" \
    "$REPO/patches/sensors/0002-hexagonrpcd-support-fast-rw-persist-registry.patch"; do
    test -f "$p" || { echo "ERROR: Missing patch $p" >&2; exit 1; }
    tr -d '\r' < "$p" | git apply --ignore-whitespace -
done

"$CC_BIN" -O2 -static -Wall -Wextra -Wno-unused-parameter \
    -Iinclude $UAPI_INC -DVERSION=\"git\" \
    libhexagonrpc/error.c libhexagonrpc/handle.c libhexagonrpc/hexagonrpc.c \
    libhexagonrpc/interface/remotectl.c libhexagonrpc/session.c \
    hexagonrpcd/apps_mem.c hexagonrpcd/apps_std.c \
    hexagonrpcd/interface/adsp_default_listener.c hexagonrpcd/interface/adsp_listener.c \
    hexagonrpcd/interface/apps_mem.c hexagonrpcd/interface/apps_std.c \
    hexagonrpcd/hexagonfs.c hexagonrpcd/hexagonfs_mapped.c \
    hexagonrpcd/hexagonfs_plat_subtype_name.c hexagonrpcd/hexagonfs_virt_dir.c \
    hexagonrpcd/iobuffer.c hexagonrpcd/listener.c \
    hexagonrpcd/localctl.c hexagonrpcd/rpcd.c hexagonrpcd/rpcd_builder.c \
    -lpthread -o "$OUT_BIN"

if command -v "$STRIP_BIN" >/dev/null 2>&1; then
    "$STRIP_BIN" "$OUT_BIN"
fi

grep -qa "Could not rename" "$OUT_BIN" || {
    echo "ERROR: Built hexagonrpcd binary missing 0002 writable registry marker" >&2
    exit 1
}

echo "BUILT_HEXAGONRPCD_OK: $OUT_BIN"
sha256sum "$OUT_BIN"
