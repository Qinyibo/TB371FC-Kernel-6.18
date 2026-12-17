#!/usr/bin/env bash
set -euo pipefail

SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUT=/var/tmp/ack-61865-build/out
BASE=/var/tmp/tb371fc-los23-local-20261128/local-test-113-drmmfix
B121=/var/tmp/tb371fc-los23-local-20261128/local-test-121-base
PACK=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/pack-test.sh

export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH

echo "=== CONFIG VERIFY ==="
grep -E "CONFIG_(ARM64_PSEUDO_NMI|HARDLOCKUP|SOFTLOCKUP|WATCHDOG_PRETIMEOUT|RCU_CPU_STALL_TIMEOUT|KALLSYMS|FRAME_POINTER|STACKTRACE=|DEBUG_BUGVERBOSE|MEMFD_ASHMEM_SHIM|PSTORE_RAM|PSTORE_CONSOLE|QCOM_WDT)=" "$OUT/.config"

echo "=== VERIFY display/0007 UNTOUCHED ==="
grep -n -C 3 "DIV_ROUND_UP" "$SRC/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_vid.c"

python3 - "$SRC/drivers/watchdog/qcom-wdt.c" << 'PY'
import sys, pathlib
p = pathlib.Path(sys.argv[1])
t = p.read_text()
if "#include <linux/sched/debug.h>" not in t:
    assert "#include <linux/panic.h>" in t
    p.write_text(t.replace("#include <linux/panic.h>", "#include <linux/panic.h>\n#include <linux/sched/debug.h>", 1))
    print("ADDED sched/debug.h")
PY

echo "=== BUILD IMAGE ==="
make -C "$SRC" O="$OUT" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j"$(nproc)" Image

echo "=== BUILT ARTIFACT CHECK ==="
ls -lh "$OUT/arch/arm64/boot/Image"
sha256sum "$OUT/arch/arm64/boot/Image"
ls -lh "$OUT/drivers/watchdog/qcom-wdt.o" \
       "$OUT/kernel/watchdog.o" \
       "$OUT/drivers/gpu/drm/msm/disp/msm_disp_snapshot_util.o" \
       "$OUT/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.o" \
       "$OUT/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.o" \
       "$OUT/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder_phys_vid.o" \
       "$OUT/drivers/gpu/drm/msm/dsi/dsi_host.o" \
       "$OUT/drivers/gpu/drm/msm/adreno/a6xx_gmu.o"

echo "=== PREPARE PAYLOAD BASE ==="
rm -rf "$B121"
cp -a "$BASE" "$B121"
# Append irqchip.gicv3_pseudo_nmi=1 nmi_watchdog=1 without altering display/PM params
python3 - "$B121/payload/cmdline" << 'PY'
import sys, pathlib
p = pathlib.Path(sys.argv[1])
cur = p.read_text().strip()
for opt in ("irqchip.gicv3_pseudo_nmi=1", "nmi_watchdog=1"):
    if opt not in cur.split():
        cur += " " + opt
p.write_text(cur + "\n")
print("CMDLINE:", cur)
PY

echo "=== PACK TEST-121 ==="
bash "$PACK" 121 "$B121"
ls -lh /mnt/d/capture/test-121-img/tb371fc-android16-firststage.img
sha256sum /mnt/d/capture/test-121-img/tb371fc-android16-firststage.img
