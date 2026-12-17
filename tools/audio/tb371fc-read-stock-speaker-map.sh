#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Read-only evidence collection on an already-running stock TB371FC 4.19.
# No GPIO export, request, pinctrl setting, register write, or reboot.
set -eu

gpio=1171
v=$(uname -r)
printf 'kernel=%s\n' "$v"
case $v in
  4.19.*) ;;
  *) printf '%s\n' 'Not a 4.19 kernel; do not use this output as stock mapping.' >&2; exit 2 ;;
esac

seen=0
found=0
for p in /sys/class/gpio/gpiochip*; do
  [ -r "$p/label" ] && [ -r "$p/base" ] && [ -r "$p/ngpio" ] || continue
  label=$(cat "$p/label")
  base=$(cat "$p/base")
  width=$(cat "$p/ngpio")
  case "$base" in ''|*[!0-9]*) continue ;; esac
  case "$width" in ''|*[!0-9]*) continue ;; esac
  [ "$width" -gt 0 ] || continue
  seen=$((seen + 1))
  printf 'GPIOCHIP label=%s base=%s count=%s\n' "$label" "$base" "$width"
  if [ "$gpio" -ge "$base" ] && [ "$gpio" -lt "$((base + width))" ]; then
    found=$((found + 1))
    printf 'GPIO_MAP global=%s chip=%s offset=%s\n' "$gpio" "$label" "$((gpio - base))"
  fi
done

printf '%s\n' 'TFA logs (a container name alone does not prove a successful speaker-ID read):'
dmesg 2>/dev/null | grep -Ei 'tfa98.*(1171|spk.?id|speaker.?id|tfa98xx_(QS|YC)[.]cnt|fallback)|speaker.?id.*tfa' | tail -30 || true
if [ "$seen" -eq 0 ]; then
  printf '%s\n' 'No GPIO chip metadata available. Do not export GPIOs to collect it.' >&2
  exit 3
fi
if [ "$found" -ne 1 ]; then
  printf '%s\n' 'GPIO 1171 did not resolve uniquely; do not infer the selected container.' >&2
  exit 4
fi
