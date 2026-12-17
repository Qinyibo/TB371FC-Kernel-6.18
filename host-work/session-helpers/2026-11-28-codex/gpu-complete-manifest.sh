set -euo pipefail
run=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno
out=$run/out
board=$out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-kexec-source.dtb
sha256sum -c "$run/build.sha256"
while IFS= read -r module; do
    file=$out/${module%.o}
    [[ $file = *.ko ]] || file+=.ko
    /usr/lib/llvm-21/bin/llvm-readelf --file-header "$file" | grep -E 'Machine:[[:space:]]+AArch64' >/dev/null
    sha256sum -- "$file"
done < "$out/modules.order" > "$run/modules.sha256.tmp"
test "$(wc -l < "$run/modules.sha256.tmp")" -eq "$(wc -l < "$out/modules.order")"
mv -- "$run/modules.sha256.tmp" "$run/modules.sha256"
sha256sum -- "$out/.config" "$out/arch/arm64/boot/Image" "$board" "$run/memory-audit.json" \
    "$run/tb371fc-reboot" "$out/Module.symvers" "$out/include/config/kernel.release" "$run/modules.sha256" \
    > "$run/build.sha256.tmp"
mv -- "$run/build.sha256.tmp" "$run/build.sha256"
sha256sum -c "$run/build.sha256"
sha256sum -c "$run/modules.sha256" > "$(dirname "$run")/modules-check.log"
wc -l "$run/modules.sha256"
