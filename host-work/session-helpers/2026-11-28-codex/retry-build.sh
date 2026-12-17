set -euo pipefail
base=/var/tmp/tb371fc-tianma-20261128-codex
workspace=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-Kernel-Evolution
cp -- "$workspace/scripts/build-tb371fc-linux618-source.sh" "$base/project/scripts/"
cd "$base/project"
ref=/var/tmp/tb371fc-evolution-6.18.64/reference.git
TB371FC_SOURCE_PROFILE=full TB371FC_SOURCE_M2=1 TB371FC_SOURCE_DISPLAY=tianma TB371FC_PON_BOOTLOADER=1 \
    bash scripts/build-tb371fc-linux618-source.sh "$ref" "$base/r108-runtime.dtb" "$base/r108-iomem.txt" "$base/m2-tianma-r2" > "$base/build-r2.log" 2>&1