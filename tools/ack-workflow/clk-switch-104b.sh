#!/usr/bin/env bash
# Add a reversible diagnostic switch to the ACK clock core that can skip the
# boot-state hold release performed by clk_sync_state().  Device links, clock
# refcounting and every other subsystem's sync_state are left untouched.
set -euo pipefail
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/clk-switch-104b.log
: > "$LOG"; exec >> "$LOG" 2>&1

echo "== which sm8250 providers register clk_sync_state? =="
grep -rn 'sync_state = clk_sync_state' "$ACKSRC/drivers/clk/qcom/" | sed 's#.*/qcom/##'

echo
echo "== patch clk.c =="
python3 - "$ACKSRC/drivers/clk/clk.c" <<'PY'
import sys
p = sys.argv[1]
s = open(p).read()

if 'clk_skip_sync_release' in s:
    print("already patched")
    sys.exit(0)

anchor = "void clk_sync_state(struct device *dev)\n{\n\tstruct clk_core *core;\n"
if anchor not in s:
    raise SystemExit("clk_sync_state anchor not found")

new = ("/*\n"
       " * TB371FC diagnostic: skip the boot-state hold release only.  Device links,\n"
       " * clock reference counts and other subsystems' sync_state are untouched.\n"
       " */\n"
       "static bool clk_skip_sync_release;\n"
       "core_param(clk_skip_sync_release, clk_skip_sync_release, bool, 0644);\n"
       "static char *clk_skip_sync_release_dev;\n"
       "core_param(clk_skip_sync_release_dev, clk_skip_sync_release_dev, charp, 0644);\n"
       "\n"
       "void clk_sync_state(struct device *dev)\n"
       "{\n"
       "\tstruct clk_core *core;\n"
       "\n"
       "\tif (clk_skip_sync_release &&\n"
       "\t    (!clk_skip_sync_release_dev ||\n"
       "\t     strstr(dev_name(dev), clk_skip_sync_release_dev))) {\n"
       "\t\tpr_info(\"TB371FC: clk sync_state release skipped for %s\\n\",\n"
       "\t\t\tdev_name(dev));\n"
       "\t\treturn;\n"
       "\t}\n")

s = s.replace(anchor, new, 1)
open(p, "w").write(s)
print("patched")
PY

echo
echo "== verify =="
sed -n '/TB371FC diagnostic/,/^\tclk_prepare_lock/p' "$ACKSRC/drivers/clk/clk.c"

echo
echo "== rebuild Image =="
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC"
make O="$ACKOUT" -j16 Image 2>&1 | grep -E 'error|Error|clk\.o|OBJCOPY|LD ' | tail -8
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
strings "$ACKOUT/arch/arm64/boot/Image" > /tmp/i104b.txt || true
grep -c 'clk_skip_sync_release' /tmp/i104b.txt || echo 0
echo DONE
