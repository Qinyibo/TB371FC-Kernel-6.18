#!/usr/bin/env bash
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/113b-include.log
: > "$LOG"; exec >> "$LOG" 2>&1
K=$ACKSRC/drivers/gpu/drm/msm/disp/dpu1/dpu_kms.c

grep -q 'drm/drm_managed.h' "$K" || python3 - "$K" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
first = s.index('#include "')
s = s[:first] + '#include <drm/drm_managed.h>\n' + s[first:]
open(p,'w').write(s)
print('include added')
PY

echo "== includes =="
grep -n 'drm_managed' "$K"

echo
echo "== rebuild =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|OBJCOPY' | tail -8
echo "rc=${PIPESTATUS[0]}"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
echo DONE
