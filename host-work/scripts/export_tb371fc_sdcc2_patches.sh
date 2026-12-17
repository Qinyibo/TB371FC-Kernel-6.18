#!/usr/bin/env bash
set -euo pipefail

linux=/var/tmp/tb371fc-evolution-6.18.64
root=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work/TB371FC-Kernel-Evolution
src="$linux/sdcc2-board/source"
dir="$root/patches/platform"
binding="$dir/0004-dt-bindings-mmc-qcom-add-sd-redriver-power-gpio.patch"
driver="$dir/0005-mmc-sdhci-msm-sequence-optional-sd-redriver.patch"
board="$dir/0006-arm64-dts-qcom-record-tb371fc-sdcc2-topology.patch"

{
  printf '%s\n\n' 'Subject: [PATCH 1/3] dt-bindings: mmc: qcom: Add SD redriver enable GPIO'
  printf '%s\n' 'Describe the external SD signal redriver enable for boards which wire' \
    'its supply to a GPIO and require it to follow card power transitions.' ''
  git -C "$src" diff -- Documentation/devicetree/bindings/mmc/sdhci-msm.yaml
} > "$binding"
{
  printf '%s\n\n' 'Subject: [PATCH 2/3] mmc: sdhci-msm: Sequence optional SD redriver'
  printf '%s\n' 'Apply the signal redriver state before changing the card supplies.' \
    'Use the existing BUS_FAIL response if the GPIO setter or' \
    'supply switch fails and deassert the GPIO on a failed power-on.' \
    'Register devres cleanup after acquiring the optional descriptor.' ''
  git -C "$src" diff -- drivers/mmc/host/sdhci-msm.c
} > "$driver"
{
  printf '%s\n\n' 'Subject: [PATCH 3/3] arm64: dts: qcom: Record TB371FC SDCC2 wiring'
  printf '%s\n' 'Describe the archived board rails, detect and redriver GPIOs, and' \
    'pin states. Keep the controller disabled at this compile stage.' ''
  git -C "$src" diff -- arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts
} > "$board"
git -C "$src" apply --cached --check "$binding" "$driver" "$board"
git -C "$src" apply --reverse --check "$binding" "$driver" "$board"
perl "$linux/source/scripts/checkpatch.pl" --no-tree --no-signoff "$binding" "$driver" "$board"
(cd "$dir" && sha256sum "${binding##*/}" "${driver##*/}" "${board##*/}")
