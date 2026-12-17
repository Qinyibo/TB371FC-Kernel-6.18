set -euo pipefail
base=/var/tmp/tb371fc-tianma-20261128-codex
mkdir "$base"
mkdir "$base/project"
tar -xf /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/tianma-project-inputs.tar -C "$base/project"
cd "$base/project"
ref=/var/tmp/tb371fc-evolution-6.18.64/reference.git
pin=fd7cfd39c88596fec816639ad83cbf3e9d316372
git -C "$ref" show -s --format='%H %s' "$pin"
archive=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-ab-002/b
cp -- "$archive/r108-runtime.dtb" "$archive/r108-iomem.txt" "$base/"
(cd "$base"; printf '%s\n' '28d75a33434590abad69ec9a5cf3d627492ade0d07c079f9cc8b230440db26d3  r108-runtime.dtb' 'df115f7f66491efac1476721e4ba2c350b7f884deb749c349152226b9bf48cf0  r108-iomem.txt' | sha256sum -c -)
findmnt -T "$base" -no FSTYPE
TB371FC_SOURCE_PROFILE=full TB371FC_SOURCE_M2=1 TB371FC_SOURCE_DISPLAY=tianma TB371FC_PON_BOOTLOADER=1 \
    bash scripts/build-tb371fc-linux618-source.sh "$ref" "$base/r108-runtime.dtb" "$base/r108-iomem.txt" "$base/m2-tianma" > "$base/build.log" 2>&1