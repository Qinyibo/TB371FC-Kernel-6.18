#!/bin/bash
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
HELP=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu
LOG=/var/tmp/ack-61865-build/logs/markers-099.log
: > "$LOG"
exec >> "$LOG" 2>&1

echo "== insert markers =="
python3 "$HELP/add-markers.py"

echo
echo "== verify markers present =="
grep -rn 'TB371FC_MK:' "$ACKSRC/drivers/gpu/drm/msm/" | sed 's#.*/msm/##' | head -12

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
START=$(date +%s)
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|warning: .*TB371FC|Image$|OBJCOPY|LD ' | tail -15
echo "rc=${PIPESTATUS[0]} elapsed=$(( $(date +%s) - START ))s"

echo
echo "== new Image =="
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
strings "$ACKOUT/arch/arm64/boot/Image" > /tmp/p099-img.txt || true
echo -n "marker strings in Image: "; grep -c 'TB371FC_MK:' /tmp/p099-img.txt || echo 0
grep -o 'TB371FC_MK:[a-z0-9_]*' /tmp/p099-img.txt | sort -u
echo DONE
