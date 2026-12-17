#!/bin/bash
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/sdhci-relink.log
: > "$LOG"
exec >> "$LOG" 2>&1
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
echo "== relink M=drivers/mmc/host =="
make O="$ACKOUT" -j16 M=drivers/mmc/host modules 2>&1 | tail -12
echo "rc=${PIPESTATUS[0]}"
echo
KO="$ACKOUT/drivers/mmc/host/sdhci-msm.ko"
echo "-- .ko in out --"
ls -l "$KO" 2>&1
ls -l "$ACKSRC/drivers/mmc/host/sdhci-msm.ko" 2>&1
SRC_KO="$ACKSRC/drivers/mmc/host/sdhci-msm.ko"
echo "-- use the freshly linked one (source tree output for M= builds) --"
sha256sum "$SRC_KO" "$KO" 2>/dev/null
strings "$SRC_KO" > /tmp/p096-s.txt || true
grep -m1 vermagic /tmp/p096-s.txt || true
echo "-- redriver-power literal in module --"
grep -c 'redriver-power' /tmp/p096-s.txt || echo 0
echo "-- CRCs --"
for sym in sdhci_add_host mmc_of_parse devm_gpiod_get_optional gpiod_set_value_cansleep devm_add_action_or_reset; do
    mod=$(modprobe --dump-modversions "$SRC_KO" 2>/dev/null | awk -v s="$sym" '$2==s {print $1; exit}')
    k=$(awk -v s="$sym" '$2==s {print $1; exit}' "$ACKOUT/Module.symvers")
    printf '%-30s module=%-12s kernel=%-12s %s\n' "$sym" "${mod:-n/a}" "${k:-n/a}" \
        "$([ -n "${mod:-}" ] && [ -n "${k:-}" ] && [ "$mod" = "$k" ] && echo MATCH || echo '-')"
done
echo DONE
