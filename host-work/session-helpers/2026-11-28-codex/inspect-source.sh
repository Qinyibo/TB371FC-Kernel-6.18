set -eu
base=/var/tmp/tb371fc-tianma-20261128-codex
old=/var/tmp/tb371fc-overnight-20261128
for n in a2 full full-safe m2-unified; do
 run=$old/$n
 board=$run/out/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-kexec-source.dtb
 if test -s "$board"; then
 printf '%s ' "$n"
 fdtget -tx "$board" /soc@0/pinctrl@f100000 gpio-reserved-ranges
 fi
done
build=$base/build-r2.log
printf 'Compiled objects / links: '; grep -Ec '  (CC|AS|LD)' "$build"
tail -5 "$build"