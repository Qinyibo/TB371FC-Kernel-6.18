#!/usr/bin/env bash
set -euo pipefail

root=/var/tmp/tb371fc-evolution-6.18.64
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work/TB371FC-Kernel-Evolution
dest="$repo/patches/platform"
binding="$dest/0001-dt-bindings-arm-qcom-add-lenovo-tb371fc.patch"
dts="$dest/0002-arm64-dts-qcom-add-tb371fc-smoke.patch"
mkdir -p "$dest"

{
  printf '%s\n\n' 'Subject: [PATCH 1/2] dt-bindings: arm: qcom: Add Lenovo TB371FC'
  printf '%s\n' 'Document the board compatible for the SM8250-based Lenovo TB371FC' \
    'so its dedicated board description can use a device-specific compatible.' ''
  git -C "$root/board/source" diff --cached --binary -- Documentation/devicetree/bindings/arm/qcom.yaml
} > "$binding"
{
  printf '%s\n\n' 'Subject: [PATCH 2/2] arm64: dts: qcom: Add TB371FC compile probe'
  printf '%s\n' 'Add a minimal board description based on the SM8250 SoC DTSI. The' \
    'archived Kona v2.1 DTB supplies the board tuple and the UART address.' \
    'Use this description for compiler and device tree checks.' ''
  git -C "$root/board/source" diff --cached --binary -- arch/arm64/boot/dts/qcom
} > "$dts"

git -C "$root/source" apply --check "$binding" "$dts"
git -C "$root/board/source" apply --cached --reverse --check "$binding" "$dts"
perl "$root/source/scripts/checkpatch.pl" --no-tree --no-signoff --ignore FILE_PATH_CHANGES "$binding" "$dts"
(cd "$dest" && sha256sum "${binding##*/}" "${dts##*/}")
