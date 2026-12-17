#!/usr/bin/env bash
# 111: identical to 110 except ftrace_dump_on_oops is dropped from the stage-2
# cmdline so the oops Call trace survives to the console.
set -euo pipefail
B=/var/tmp/tb371fc-los23-local-20261128
RUN=$B/local-test-111-oops
SRC=$B/local-test-110-dsi-xfer
GENCPIO=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio
HELPERS=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts
CARRIER=/var/tmp/tb371fc-overnight-20261128
INPUT=/var/tmp/tb371fc-adreno-20261128-ubuntu

rm -rf "$RUN"; mkdir -p "$RUN"; cp -a "$SRC/payload" "$RUN/payload"; cd "$RUN"

echo "== cmdline: drop ftrace_dump_on_oops only =="
before=$(cat payload/cmdline)
after=$(printf '%s' "$before" | sed 's/ ftrace_dump_on_oops//')
printf '%s\n' "$after" > payload/cmdline
echo "before: $(printf '%s' "$before" | tr ' ' '\n' | grep -c .) tokens"
echo "after : grep result -> $(grep -c 'ftrace_dump_on_oops' payload/cmdline || true)"
grep -o 'tb371fc_dsi_delay_ms=[0-9]*' payload/cmdline

echo
echo "== Image unchanged (=110) =="
sha256sum payload/Image

(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS; cat SHA256SUMS)
TB371FC_SOURCE_DISPLAY=tianma python3 "$HELPERS/verify-tb371fc-linux618-source.py" \
    payload/Image payload/board.dtb payload/memory-audit.json --display tianma

IMAGE=$RUN/tb371fc-android16-firststage.img
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
bash "$HELPERS/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
    --reboot-helper "$INPUT/m2-adreno/tb371fc-reboot" \
    "$CARRIER/r108-v37/out/arch/arm64/boot/Image" "$CARRIER/recovery-backup.img" \
    "$CARRIER/probe-base/s1/bin/busybox" "$GENCPIO" \
    /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg \
    /var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot \
    "$RUN/payload" "$IMAGE" 2>&1 | tail -2
sha256sum "$IMAGE"
mkdir -p /mnt/d/capture/test-111-img; cp "$IMAGE" /mnt/d/capture/test-111-img/
echo DONE
