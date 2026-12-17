#!/system/bin/sh
# Only for the same physical test unit already running untouched stock 4.19.
# Does not export, request, change or pulse GPIO; does not load drivers or replay audio.
set -eu
case "$(uname -r)" in
  4.19.*) ;;
  *) echo 'Run manually on the original 4.19 build; no action taken.' >&2; exit 2 ;;
esac
board="$(getprop ro.product.vendor.device)"
boot_board="$(getprop ro.boot.hwboardid)"
case "$board:$boot_board" in
  *TB371FC*|*tb371fc*|*spinel*|*:SOVP_Prc) ;;
  *) echo 'Unexpected board; no action taken.' >&2; exit 3 ;;
esac
echo '=== GPIO chip containing legacy GPIO 1171 ==='
found=0
for c in /sys/class/gpio/gpiochip* /sys/bus/gpio/devices/gpiochip*; do
  [ -r "$c/base" ] && [ -r "$c/ngpio" ] || continue
  base=$(cat "$c/base"); count=$(cat "$c/ngpio")
  case "$base:$count" in *[!0-9:]*) continue ;; esac
  if [ "$base" -le 1171 ] && [ "$((base+count))" -gt 1171 ]; then
    offset=$((1171-base))
    printf 'label=%s base=%s lines=%s offset=%s path=%s\n' "$(cat "$c/label" 2>/dev/null || true)" "$base" "$count" "$offset" "$(readlink -f "$c")"
    found=1
  fi
done
if [ "$found" -eq 0 ] && [ -r /sys/kernel/debug/gpio ]; then
  awk '/^gpiochip/ { n=split($2,c,"-"); if(n>=2 && c[1]+0<=1171 && c[2]+0>=1171) print } /gpio-1171([^0-9]|$)/ {print}' /sys/kernel/debug/gpio
fi
echo '=== Boot evidence (candidate lines; defaults/preloads are not a selection) ==='
dmesg 2>/dev/null | grep -iE 'tfa98xx_(yc|qs)\.cnt|tfa.*spk[_ -]?id|gpio[-_ ]?1171' | tail -48 || :
echo 'If this does not show a confirmed original driver selection, do not guess QS or YC.'
