#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Produce a new offline directory. A partial output without SHA256SUMS is invalid.
set -euo pipefail
if [[ $# != 4 ]]; then
    echo "usage: $0 build_dir boot_input live-buildids.tsv new_release_dir" >&2
    exit 2
fi
here=$(dirname "$(realpath "$0")")
build=$(realpath "$1")
boot=$(realpath "$2")
ids=$(realpath "$3")
dest=$(realpath -m "$4")
exec 9>"$build/.build.lock"
flock -n 9
# The input build cannot attest to its own ABI. Check both export tables
# (including provider, namespace and visibility) against the board release.
(cd "$build" && sha256sum --strict -c "$here/symvers.sha256")
(cd "$build/out" && sha256sum --strict -c "$here/config.sha256")
(cd "$build" && sha256sum --strict -c build.sha256 && sha256sum --quiet --strict -c modules.sha256)
host=$(realpath "${AOSP_HOST_BIN:?set AOSP_HOST_BIN to out/host/linux-x86/bin}")
(cd "$host" && sha256sum -c "$here/host.sha256")
cmp "$here/src.id" "$build/source.current"
mkdir "$dest"
cd "$dest"
python3 -B "$here/stage.py" "$build" modules
python3 -B "$here/codecheck.py" modules
bash "$here/../config-audit/gate.sh" "$build/out" modules/boot modules/vendor "$ids" gate --require-m3
export PATH="$host:$PATH"
mkdir boot
(cd boot && python3 -B "$here/pack-boot.py" "$boot" "$build/out/arch/arm64/boot/Image.gz" "$dest/modules/boot")
# The Android product installs modules/vendor into its own EROFS image.
sha256sum boot/boot.img modules/sources.tsv modules/{boot,vendor}/*.ko gate/modules.tsv > SHA256SUMS
sha256sum -c SHA256SUMS
