#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== where is the Redriver printk in our tree ==="
grep -rn 'Redriver power enable gpio' "$OUR/drivers" 2>/dev/null | head -5
echo
echo "=== redriver references in our tree ==="
grep -rn 'redriver' "$OUR/drivers/mmc" 2>/dev/null | head -10
echo
echo "=== DTB: redriver-power property ==="
DTB=/mnt/d/capture/test-095-img/../x  # placeholder
DTB2=/var/tmp/verify-090/rd/payload/board.dtb
fdtget -p "$DTB2" /soc@0/sdhci@8804000 2>/dev/null | grep -i redriver || echo "(not under /soc@0/sdhci@8804000)"
for n in $(fdtget -l "$DTB2" /soc@0 2>/dev/null); do :; done
echo "-- search whole dtb for redriver --"
strings "$DTB2" | grep -i redriver
echo
echo "=== ACK .config: MMC_SDHCI_MSM ==="
grep -E '^CONFIG_MMC_SDHCI|^CONFIG_MMC=' /var/tmp/ack-61865-build/out/.config
