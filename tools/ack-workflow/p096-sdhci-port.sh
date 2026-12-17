#!/bin/bash
# Port patch 0005 (optional SD redriver sequencing) into the ACK tree and
# rebuild only sdhci-msm.ko.
set -euo pipefail

ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
PATCH=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-sd-live/patches/platform/0005-mmc-sdhci-msm-sequence-optional-sd-redriver.patch
LOG=/var/tmp/ack-61865-build/logs/sdhci-redriver-port.log
: > "$LOG"
exec >> "$LOG" 2>&1

echo "== before: occurrences of redriver in ACK source =="
grep -c 'redriver_power_gpio' "$ACKSRC/drivers/mmc/host/sdhci-msm.c" || echo 0

echo
echo "== apply 0005 =="
cd "$ACKSRC"
if grep -q 'redriver_power_gpio' drivers/mmc/host/sdhci-msm.c; then
    echo "already applied, skipping"
else
    patch -p1 --fuzz=0 --no-backup-if-mismatch < "$PATCH"
fi
echo "after: occurrences = $(grep -c 'redriver_power_gpio' drivers/mmc/host/sdhci-msm.c)"

echo
echo "== rebuild drivers/mmc/host/ =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
make O="$ACKOUT" -j16 drivers/mmc/host/ 2>&1 | tail -12
echo "build rc=${PIPESTATUS[0]}"

echo
echo "== verify sdhci-msm.ko =="
KO="$ACKOUT/drivers/mmc/host/sdhci-msm.ko"
ls -l "$KO"
sha256sum "$KO"
strings "$KO" > /tmp/p096-strings.txt || true
grep -m1 vermagic /tmp/p096-strings.txt || true
echo "-- redriver string present in module? --"
grep -c 'redriver-power' /tmp/p096-strings.txt || echo 0
echo "-- CRC spot check --"
for sym in sdhci_add_host mmc_of_parse devm_gpiod_get_optional gpiod_set_value_cansleep devm_add_action_or_reset; do
    mod=$(modprobe --dump-modversions "$KO" 2>/dev/null | awk -v s="$sym" '$2==s {print $1; exit}')
    k=$(awk -v s="$sym" '$2==s {print $1; exit}' "$ACKOUT/Module.symvers")
    printf '%-30s module=%-12s kernel=%-12s %s\n' "$sym" "${mod:-n/a}" "${k:-n/a}" \
        "$([ -n "${mod:-}" ] && [ -n "${k:-}" ] && [ "$mod" = "$k" ] && echo MATCH || echo '-')"
done
echo DONE
