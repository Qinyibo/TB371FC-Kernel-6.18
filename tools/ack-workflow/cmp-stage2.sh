#!/bin/bash
for tag in 094 095; do
  f=/mnt/d/capture/test-$tag/console-cdc.txt
  echo "######## $tag : stage-2 section (after last STAGE1 END) ########"
  n=$(grep -n 'TB371FC-R108-STAGE1 END' "$f" | tail -1 | cut -d: -f1)
  echo "marker line=$n  total=$(wc -l < "$f")"
  tail -n +"$n" "$f" | grep -aE 'sdhci|mmc0|mmcblk|redriver|card' | head -25
  echo
done
