#!/usr/bin/env bash
set -euo pipefail

root=/var/tmp/tb371fc-evolution-6.18.64
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work/TB371FC-Kernel-Evolution
dest="$repo/patches/platform/0003-arm64-dts-qcom-record-tb371fc-ufs-topology.patch"
source="$root/ufs-board/source"
compiled="$root/ufs-board/out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dtb"

test -s "$compiled"
git -C "$source" diff --check
{
  printf '%s\n\n' 'Subject: [PATCH] arm64: dts: qcom: Describe TB371FC UFS supplies'
  printf '%s\n' 'Describe the board-specific rails and reset wiring for the UFS host' \
    'and PHY using the archived TB371FC trees and the same-board Linux 6.12' \
    'regulator topology. Keep the SoC default disabled state pending' \
    'reference clock and early module loading verification.' ''
  git -C "$source" diff -- arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts
} > "$dest"
git -C "$source" apply --cached --check "$dest"
git -C "$source" apply --reverse --check "$dest"
perl "$root/source/scripts/checkpatch.pl" --no-tree --no-signoff "$dest"
sha256sum "$dest" "$compiled"
