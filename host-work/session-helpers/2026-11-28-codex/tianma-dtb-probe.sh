#!/usr/bin/env bash
set -euo pipefail
base=/var/tmp/tb371fc-tianma-20261128-codex
run=$base/m2-tianma-r2
qcom=$run/source/arch/arm64/boot/dts/qcom
prior=/var/tmp/tb371fc-overnight-20261128/m2-unified/out/arch/arm64/boot/Image
probe=$base/dtb-probe
mkdir -p "$probe"
cp -- "$qcom/sm8250-lenovo-tb371fc-kexec-source.dts" "$probe/"
python3 "$base/project/scripts/prepare-tb371fc-kexec-memory.py" \
    --diagnostic "$run/out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-usb2-ufs.dtb" \
    --runtime "$base/r108-runtime.dtb" --iomem "$base/r108-iomem.txt" \
    --fdtget "$(command -v fdtget)" --fdtput "$(command -v fdtput)" \
    --load-start 0xa4000000 --load-end 0xae200000 --output "$probe/reference.dtb" \
    --dtsi-output "$probe/sm8250-lenovo-tb371fc-kexec-memory.dtsi" --unattended --pon-bootloader \
    > "$probe/memory-audit.json"
/usr/lib/llvm-21/bin/clang -E -nostdinc -undef -D__DTS__ -x assembler-with-cpp \
    -I "$qcom" -I "$run/source/scripts/dtc/include-prefixes" \
    "$probe/sm8250-lenovo-tb371fc-kexec-source.dts" -o "$probe/board.dts.pre"
"$run/out/scripts/dtc/dtc" -I dts -O dtb -o "$probe/board.dtb" "$probe/board.dts.pre" 2>"$probe/dtc.log"
verifier=$base/project/scripts/verify-tb371fc-linux618-source.py
python3 "$verifier" "$prior" "$probe/board.dtb" "$probe/memory-audit.json" --display tianma
cp -- "$probe/board.dtb" "$probe/wrong-reserve.dtb"
fdtput -t x "$probe/wrong-reserve.dtb" /soc@0/pinctrl@f100000 gpio-reserved-ranges 28 4
if python3 "$verifier" "$prior" "$probe/wrong-reserve.dtb" "$probe/memory-audit.json" --display tianma \
    >"$probe/wrong-reserve.log" 2>&1; then
    echo 'Verifier unexpectedly accepted GPIO40–43'
    exit 1
fi
grep -F 'TLMM must reserve GPIO28' "$probe/wrong-reserve.log"
grep -F '"usable_bytes":' "$probe/memory-audit.json"
fdtget -tx "$probe/board.dtb" /soc@0/pinctrl@f100000 gpio-reserved-ranges
fdtget -tx "$probe/board.dtb" /soc@0/pinctrl@f100000 wakeup-parent /soc@0/interrupt-controller@b220000 phandle
