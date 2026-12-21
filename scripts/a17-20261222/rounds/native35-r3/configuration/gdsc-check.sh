#!/bin/sh
set -eu
export PATH=/bin:/usr/bin:/sbin:/usr/sbin LC_ALL=C
R=/mnt/e/TB371FC-Repair-1219
P=$R/build-01a291a2-r2
Q=$R/native35-01a291a2-r3
N=/root/ack-net.A9YKhA
B=/root/ack-10a.KE7rGK
U=$R/TB371FC-Kernel-Evolution/aosp17/kernel/unified
cd "$N/build"
set -o pipefail
C="$Q/configuration"
T=$(mktemp -d "$N/build/gdsc.XXXXXX")
tag=${T##*/}
echo "BEGIN $tag"
sed '/^for i in live six android gki/,$d' kquery.9HZaXx/run.sh | grep -v '^/usr/lib/llvm21/bin/clang ' > "$T/run.sh"
cat >> "$T/run.sh" <<'END'
set -eu
cd "$t"
export KCONFIG_WARN_UNKNOWN_SYMBOLS=1
for k in android gki six live; do
 for x in omit y m; do
  dir="$t/$k-$x"; mkdir "$dir"; cd "$dir"
  input=$p/result/$k.request
  if [ "$x" = omit ];then
    sed '/^CONFIG_QCOM_GDSC=/d' "$input" > .config
  else
    sed "s/^CONFIG_QCOM_GDSC=.*/CONFIG_QCOM_GDSC=$x/" "$input" > .config
  fi
  KCONFIG_CONFIG="$dir/.config" "$o/conf" --olddefconfig "$src/Kconfig" > parse.log 2>&1
  cmp .config "$p/result/$k.config"
  warn=$(grep -c "invalid for QCOM_GDSC" parse.log || :)
  result=$(grep '^CONFIG_QCOM_GDSC=' .config | cut -d= -f2)
  carrier=$(grep '^CONFIG_COMMON_CLK_QCOM=' .config | cut -d= -f2)
  test "$result" = y
  if [ "$x" = m ]; then test "$warn" = 1;else test "$warn" = 0;fi
  echo "$k $x $result $carrier $warn $(sha256sum .config|cut -d' ' -f1)"
 done
done
END
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$N" /bin/sh "/build/$tag/run.sh" "$tag" audit.PncZov > "$C/gdsc-check.log" 2>&1 || { tail -4 "$C/gdsc-check.log"; exit 12; }
tail -4 "$C/gdsc-check.log";echo 'PASS 12 independent expansions, byte-identical'
