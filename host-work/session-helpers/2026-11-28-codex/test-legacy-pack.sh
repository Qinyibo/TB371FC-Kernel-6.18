#!/usr/bin/env bash
set -euo pipefail
workspace=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-Kernel-Evolution
base=/var/tmp/tb371fc-tianma-20261128-codex
carrier=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
kexec=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
for name in build-tb371fc-linux618-diagnostic.sh build-tb371fc-r108-recovery-load-check.sh pack-tb371fc-source-recovery.sh; do
    cp -- "$workspace/scripts/$name" "$base/project/scripts/"
done
bash "$base/project/scripts/pack-tb371fc-source-recovery.sh" \
    "$carrier/a2" "$carrier/r108-v37" "$carrier/recovery-backup.img" \
    "$carrier/probe-base/s1/bin/busybox" "$mkbootimg" "$kexec" "$base/legacy-pack-check" \
    >"$base/legacy-pack.log" 2>&1
tail -12 "$base/legacy-pack.log"
