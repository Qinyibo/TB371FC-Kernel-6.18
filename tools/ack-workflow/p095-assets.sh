#!/bin/bash
set -u
B=/var/tmp/tb371fc-los23-local-20261128
echo "=== 092/094 run dirs ==="
ls -d $B/local-test-092* $B/local-test-094* 2>/dev/null
echo
echo "=== candidate standard DTB (no timeout-sec) ==="
for d in /var/tmp/verify-090/rd/payload/board.dtb /var/tmp/verify-093/rd/payload/board.dtb /var/tmp/verify-094/rd/payload/board.dtb $B/local-test-094-wdt-clamp/payload/board.dtb; do
  [ -f "$d" ] || continue
  ts=$(fdtget -t x "$d" /soc@0/watchdog@17c10000 timeout-sec 2>/dev/null || echo "-")
  # try alternate node paths
  if [ "$ts" = "-" ]; then
    for n in /soc/watchdog@17c10000 /watchdog@17c10000; do
      v=$(fdtget -t x "$d" "$n" timeout-sec 2>/dev/null) && [ -n "$v" ] && ts="$n=$v" && break
    done
  fi
  printf '%-70s %s  timeout-sec=%s\n' "$d" "$(sha256sum "$d" | cut -c1-16)" "$ts"
done
echo
echo "=== tools exist ==="
for p in /var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio \
         /var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/tb371fc-reboot \
         /var/tmp/tb371fc-overnight-20261128/r108-v37/out/arch/arm64/boot/Image \
         /var/tmp/tb371fc-overnight-20261128/probe-base/s1/bin/busybox \
         /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg \
         /var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot/sbin/kexec; do
  [ -e "$p" ] && echo "OK   $p" || echo "MISS $p"
done
echo
echo "=== find OEM recovery backup (sha 2fb51812...) ==="
find /var/tmp -maxdepth 4 -name '*recovery*.img' -size +50M 2>/dev/null | head -8 | while read -r f; do
  printf '%s  %s\n' "$(sha256sum "$f" | cut -c1-16)" "$f"
done
