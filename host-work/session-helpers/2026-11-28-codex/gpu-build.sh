set -euo pipefail
workspace=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4
repo=$workspace/work/TB371FC-Kernel-Evolution-GPU
previous=/var/tmp/tb371fc-tianma-20261128-codex
base=/var/tmp/tb371fc-adreno-20261128-ubuntu
mkdir -p "$base/project"
tar -xf "$workspace/work/adreno-project-inputs.tar" -C "$base/project"
for file in scripts/build-tb371fc-linux618-source.sh scripts/verify-tb371fc-linux618-source.py \
    patches/diagnostic/0006-arm64-dts-qcom-enable-adreno-in-tb371fc-kexec-profile.patch; do
    sed 's/\r$//' "$repo/$file" > "$base/project/$file"
done
cd "$previous"
printf '%s\n' '28d75a33434590abad69ec9a5cf3d627492ade0d07c079f9cc8b230440db26d3  r108-runtime.dtb' \
    'df115f7f66491efac1476721e4ba2c350b7f884deb749c349152226b9bf48cf0  r108-iomem.txt' | sha256sum -c -
cd "$base/project"
TB371FC_SOURCE_PROFILE=full TB371FC_SOURCE_M2=1 TB371FC_SOURCE_DISPLAY=tianma \
TB371FC_SOURCE_ADRENO=1 TB371FC_PON_BOOTLOADER=1 \
    bash scripts/build-tb371fc-linux618-source.sh /var/tmp/tb371fc-evolution-6.18.64/reference.git \
    "$previous/r108-runtime.dtb" "$previous/r108-iomem.txt" "$base/m2-adreno" > "$base/build.log" 2>&1
