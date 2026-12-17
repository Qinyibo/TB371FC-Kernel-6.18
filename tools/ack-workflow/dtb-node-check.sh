#!/bin/bash
set -u
DTB=/var/tmp/verify-090/rd/payload/board.dtb
echo "=== /soc@0 nodes containing 8804000 or sdcc ==="
fdtget -l "$DTB" /soc@0 | grep -iE '8804000|mmc|sdhci|sdcc'
echo
echo "=== node properties for the 8804000 node(s) ==="
for n in $(fdtget -l "$DTB" /soc@0 | grep -iE '8804000'); do
  echo "--- /soc@0/$n ---"
  fdtget -p "$DTB" "/soc@0/$n"
  echo "compatible: $(fdtget -t s "$DTB" "/soc@0/$n" compatible 2>/dev/null)"
  echo "status: $(fdtget -t s "$DTB" "/soc@0/$n" status 2>/dev/null)"
  echo "redriver-power-gpios: $(fdtget -t x "$DTB" "/soc@0/$n" redriver-power-gpios 2>/dev/null || echo none)"
done
echo
echo "=== 095 console: module load lines / errors ==="
grep -aE 'tb371fc-ktz8866|sdhci_msm|panel-novatek|module|disagrees|Unknown symbol|version magic|loading out-of-tree' \
  /mnt/d/capture/test-095/console-cdc.txt | tail -25
