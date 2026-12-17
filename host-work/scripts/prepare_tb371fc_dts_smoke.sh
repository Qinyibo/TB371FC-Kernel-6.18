#!/usr/bin/env bash
set -euo pipefail

work=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work
reference=/var/tmp/tb371fc-evolution-6.18.64/source
workspace=/var/tmp/tb371fc-evolution-6.18.64/board
src="$workspace/source"
out="$workspace/out"
evidence="$work/tb371fc-dts-smoke"
base=fd7cfd39c88596fec816639ad83cbf3e9d316372

mkdir -p "$workspace" "$evidence"
test "$(git -C "$reference" rev-parse HEAD)" = "$base"
if [[ ! -e "$src/.git" ]]; then
  git -C "$reference" worktree add --quiet --detach "$src" "$base"
fi
test "$(git -C "$src" rev-parse HEAD)" = "$base"

python3 - "$src" <<'PY'
from pathlib import Path
import sys

source = Path(sys.argv[1])
bindings = source / 'Documentation/devicetree/bindings/arm/qcom.yaml'
build = source / 'arch/arm64/boot/dts/qcom/Makefile'
board = build.parent / 'sm8250-lenovo-tb371fc.dts'

changes = [
    (bindings, '              - qcom,qrb5165-rb5\n', '              - lenovo,tb371fc\n              - qcom,qrb5165-rb5\n'),
    (build, 'dtb-$(CONFIG_ARCH_QCOM)\t+= sm8250-hdk.dtb\n',
     'dtb-$(CONFIG_ARCH_QCOM)\t+= sm8250-hdk.dtb\ndtb-$(CONFIG_ARCH_QCOM)\t+= sm8250-lenovo-tb371fc.dtb\n'),
]
for file, old, new in changes:
    text = file.read_text()
    if new in text:
        continue
    if text.count(old) != 1:
        raise ValueError(f'Unexpected insertion point in {file.name}')
    file.write_text(text.replace(old, new))

board.write_text('''// SPDX-License-Identifier: BSD-3-Clause
/dts-v1/;

#include "sm8250.dtsi"

/ {
\tmodel = "Lenovo Xiaoxin Pad Pro 12.7 (TB371FC)";
\tcompatible = "lenovo,tb371fc", "qcom,sm8250";

\t/* Match the reference Kona v2.1 boot DTB selection tuple. */
\tqcom,msm-id = <0x164 0x20001>;
\tqcom,board-id = <0 0>;

\taliases {
\t\tserial0 = &uart2;
\t};

\tchosen {
\t\tstdout-path = "serial0:115200n8";
\t};
};

&qupv3_id_0 {
\tstatus = "okay";
};

&uart2 {
\tstatus = "okay";
};
''')
PY

git -C "$src" add -- Documentation/devicetree/bindings/arm/qcom.yaml arch/arm64/boot/dts/qcom/Makefile arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts
git -C "$src" diff --cached --check
git -C "$src" diff --cached --binary > "$evidence/0001-arm64-dts-qcom-add-tb371fc-smoke.patch"

kernel_make=(make --no-print-directory -C "$src" "O=$out" ARCH=arm64 LLVM=-21)
"${kernel_make[@]}" defconfig
"${kernel_make[@]}" -j4 qcom/sm8250-lenovo-tb371fc.dtb

dtb="$out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dtb"
"$out/scripts/dtc/dtc" -q -q -q -I dtb -O dts "$dtb" > "$workspace/tb371fc-smoke.dts"
grep -Eq 'compatible = "lenovo,tb371fc.*qcom,sm8250";' "$workspace/tb371fc-smoke.dts"
grep -Fq 'stdout-path = "serial0:115200n8";' "$workspace/tb371fc-smoke.dts"
grep -Fq 'serial0 = "/soc@0/geniqup@9c0000/serial@988000";' "$workspace/tb371fc-smoke.dts"
cp -- "$dtb" "$evidence/"
cp -- "$out/.config" "$evidence/config"
(cd "$evidence" && sha256sum config sm8250-lenovo-tb371fc.dtb 0001-arm64-dts-qcom-add-tb371fc-smoke.patch | tee SHA256SUMS)
