#!/usr/bin/env bash
# Read-only audit of Linux 6.18.65 + Android 17 QPR2 8GB memory optimization knobs on TB371FC.
set -euo pipefail

if ! command -v adb >/dev/null 2>&1; then
  echo "ERROR: adb not found in PATH" >&2
  exit 1
fi

adb wait-for-device

adb shell '
  echo "=== TB371FC 8GB Memory Stack Audit ==="
  echo "kernel=$(uname -r) page_size=$(getconf PAGESIZE)"
  echo "vm.swappiness=$(cat /proc/sys/vm/swappiness 2>/dev/null || echo N/A)"
  echo "mglru_enabled=$(cat /sys/kernel/mm/lru_gen/enabled 2>/dev/null || echo N/A)"
  echo "damon_reclaim_enabled=$(cat /sys/module/damon_reclaim/parameters/enabled 2>/dev/null || echo N/A)"
  echo "damon_min_age=$(cat /sys/module/damon_reclaim/parameters/min_age 2>/dev/null || echo N/A)"
  echo "zram_comp_algo=$(cat /sys/block/zram0/comp_algorithm 2>/dev/null || echo N/A)"
  echo "zram_disksize=$(cat /sys/block/zram0/disksize 2>/dev/null || echo N/A)"
  echo "zram_backing_dev=$(cat /sys/block/zram0/backing_dev 2>/dev/null || echo N/A)"
  echo "zram_mm_stat=$(cat /sys/block/zram0/mm_stat 2>/dev/null || echo N/A)"
  echo "zram_bd_stat=$(cat /sys/block/zram0/bd_stat 2>/dev/null || echo N/A)"
  echo "mthp_16k=$(cat /sys/kernel/mm/transparent_hugepage/hugepages-16kB/enabled 2>/dev/null || echo N/A)"
  echo "mthp_64k=$(cat /sys/kernel/mm/transparent_hugepage/hugepages-64kB/enabled 2>/dev/null || echo N/A)"
  echo "mthp_2048k=$(cat /sys/kernel/mm/transparent_hugepage/hugepages-2048kB/enabled 2>/dev/null || echo N/A)"
  echo "mmd.zram.enabled=$(getprop mmd.zram.enabled)"
  echo "mmd.zram.recompression.enabled=$(getprop mmd.zram.recompression.enabled)"
  echo "mmd.zram.writeback.enabled=$(getprop mmd.zram.writeback.enabled)"
  echo "mmd.zram.writeback.partition_name=$(getprop mmd.zram.writeback.partition_name)"
  echo "cgroup_v2_controllers=$(cat /sys/fs/cgroup/cgroup.controllers 2>/dev/null || echo N/A)"
'
