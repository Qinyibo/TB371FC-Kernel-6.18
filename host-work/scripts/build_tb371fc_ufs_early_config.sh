#!/usr/bin/env bash
set -euo pipefail

kernel_workspace=/var/tmp/tb371fc-evolution-6.18.64
work=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work
project="$work/TB371FC-Kernel-Evolution"
build="$kernel_workspace/ufs-early"
src="$build/source"
out="$build/out"
results="$work/tb371fc-ufs-early-build"
base=fd7cfd39c88596fec816639ad83cbf3e9d316372

mkdir -p "$build" "$results"
if [[ ! -e "$src/.git" ]]; then
  git -C "$kernel_workspace/source" worktree add --quiet --detach "$src" "$base"
  git -C "$src" apply "$project"/patches/platform/000[12]-*.patch
  git -C "$src" apply "$project"/patches/platform/0003-arm64-dts-qcom-record-tb371fc-ufs-topology.patch
fi
test "$(git -C "$src" rev-parse HEAD)" = "$base"
git -C "$src" diff --check
printf 'Base commit: %s\n' "$base"
clang-21 --version | head -n 1
ld.lld-21 --version

kernel_make=(make --no-print-directory -C "$src" "O=$out" ARCH=arm64 LLVM=-21)
"${kernel_make[@]}" defconfig
cp -- "$out/.config" "$results/baseline.config"
(cd "$out" && "$src/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" "$project/configs/tb371fc-ufs-early.config")
"${kernel_make[@]}" olddefconfig
"$src/scripts/diffconfig" "$results/baseline.config" "$out/.config" | tee "$results/config.diff"
grep -Fxq 'CONFIG_SCSI_UFS_QCOM=y' "$out/.config"
grep -Fxq 'CONFIG_PHY_QCOM_QMP=y' "$out/.config"
grep -Fxq 'CONFIG_PHY_QCOM_QMP_UFS=y' "$out/.config"
"${kernel_make[@]}" -j12 Image.gz qcom/sm8250-lenovo-tb371fc.dtb

grep -E '(^|/)ufs-qcom\.ko$' "$out/modules.builtin"
grep -E '(^|/)phy-qcom-qmp-ufs\.ko$' "$out/modules.builtin"
python3 "$work/verify_tb371fc_ufs_dtb.py" "$out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dtb"
cp -- "$out/.config" "$results/config"
cp -- "$out/arch/arm64/boot/Image.gz" "$out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dtb" "$out/modules.builtin" "$results/"
(cd "$results" && sha256sum config Image.gz sm8250-lenovo-tb371fc.dtb modules.builtin config.diff | tee SHA256SUMS)
