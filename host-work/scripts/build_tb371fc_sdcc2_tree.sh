#!/usr/bin/env bash
set -euo pipefail

linux=/var/tmp/tb371fc-evolution-6.18.64
work=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work
project="$work/TB371FC-Kernel-Evolution"
build="$linux/sdcc2-board"
src="$build/source"
out="${TB371FC_SDCC2_OUT_DIR:-$build/out}"
results="$work/tb371fc-sdcc2-build"
board=arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts
driver=drivers/mmc/host/sdhci-msm.c
binding=Documentation/devicetree/bindings/mmc/sdhci-msm.yaml
base=fd7cfd39c88596fec816639ad83cbf3e9d316372

mkdir -p "$build" "$results"
if [[ ! -e "$src/.git" ]]; then
  git -C "$linux/source" worktree add --quiet --detach "$src" "$base"
  git -C "$src" apply "$project"/patches/platform/000[12]-*.patch
  git -C "$src" apply "$project"/patches/platform/0003-arm64-dts-qcom-record-tb371fc-ufs-topology.patch
  git -C "$src" add -- Documentation/devicetree/bindings/arm/qcom.yaml arch/arm64/boot/dts/qcom
fi
test "$(git -C "$src" rev-parse HEAD)" = "$base"
for path in "$driver" "$binding" "$board"; do
  git -C "$src" show ":$path" > "$src/$path"
done
python3 "$work/prepare_tb371fc_sdcc2.py" "$src"
git -C "$src" diff --check
make_args=(make --no-print-directory -C "$src" "O=$out" ARCH=arm64 LLVM=-21
           "KCFLAGS=-fdebug-prefix-map=$out=/tb371fc-build")
"${make_args[@]}" defconfig
grep -Fxq 'CONFIG_MMC_SDHCI_MSM=y' "$out/.config"
"${make_args[@]}" -j6 drivers/mmc/host/sdhci-msm.o qcom/sm8250-lenovo-tb371fc.dtb

dtb="$out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dtb"
python3 "$work/verify_tb371fc_ufs_dtb.py" "$dtb"
python3 "$work/verify_tb371fc_sdcc2_dtb.py" "$dtb"
llvm-nm-21 -u "$out/drivers/mmc/host/sdhci-msm.o" | grep -E 'gpiod_set_value_cansleep|devm_gpiod_get_optional'
cp -- "$dtb" "$results/"
cp -- "$out/.config" "$results/config"
cp -- "$out/drivers/mmc/host/sdhci-msm.o" "$results/"
(cd "$results" && sha256sum config sdhci-msm.o sm8250-lenovo-tb371fc.dtb | tee SHA256SUMS)
