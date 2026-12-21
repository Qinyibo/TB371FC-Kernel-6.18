#!/bin/bash
set -euo pipefail
test "$(id -u)" = 1000
test ! -w /input
cd /work
export AOSP_HOST_BIN=/work/out/host/linux-x86/bin
echo VERIFY_INIT
root=/input/meta7
args=()
for p in system vendor system_ext; do
 args+=("--out_${p}=$root/$p/" -p "$root/$p/etc/passwd")
 for c in "$root/$p/etc/selinux/"*property_contexts;do args+=("--property-contexts=$c");done
done
"$AOSP_HOST_BIN/host_init_verifier" "${args[@]}"
echo INIT_OK
/bin/bash /input/check-c208-vintf.sh "$root" "$root/running.config"
echo VINTF_OK
