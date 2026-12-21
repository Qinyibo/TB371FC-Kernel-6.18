#!/bin/bash
# Fix the ACK backlight module config and build just that module.
set -u
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
OUT=/var/tmp/ack-61865-build/out
LOG=/var/tmp/ack-61865-build/logs/module-ktz8866-fix.log
: > "$LOG"
exec >> "$LOG" 2>&1

echo "== 1. dependency state =="
grep -nE '^CONFIG_(REGMAP_I2C|REGMAP|OF|GPIOLIB)\b' "$OUT/.config" || echo "(some missing)"

echo
echo "== 2. rewrite Kconfig entry (add select REGMAP_I2C) =="
python3 - "$SRC/drivers/video/backlight/Kconfig" <<'PYEOF'
import sys, re
p = sys.argv[1]
s = open(p).read()
block = """config BACKLIGHT_TB371FC_KTZ8866
\ttristate "Kinetic KTZ8866 backlight (TB371FC board)"
\tdepends on BACKLIGHT_CLASS_DEVICE && I2C && OF && GPIOLIB
\tselect REGMAP_I2C
\thelp
\t  Backlight driver for the KTZ8866 controller as wired on the
\t  TB371FC (spinel) board.  Ported from the device tree patch set.
"""
new, n = re.subn(r"config BACKLIGHT_TB371FC_KTZ8866\n(?:\t.*\n)+", block, s, count=1)
if n == 0:
    print("KCONFIG_PATCH=not-found")
else:
    open(p, "w").write(new)
    print("KCONFIG_PATCH=ok")
PYEOF
grep -n -A6 'config BACKLIGHT_TB371FC_KTZ8866' "$SRC/drivers/video/backlight/Kconfig"

echo
echo "== 3. force =m in out/.config, then olddefconfig =="
if grep -q '^CONFIG_BACKLIGHT_TB371FC_KTZ8866=' "$OUT/.config"; then
    sed -i 's/^CONFIG_BACKLIGHT_TB371FC_KTZ8866=.*/CONFIG_BACKLIGHT_TB371FC_KTZ8866=m/' "$OUT/.config"
elif grep -q '^# CONFIG_BACKLIGHT_TB371FC_KTZ8866 is not set' "$OUT/.config"; then
    sed -i 's/^# CONFIG_BACKLIGHT_TB371FC_KTZ8866 is not set/CONFIG_BACKLIGHT_TB371FC_KTZ8866=m/' "$OUT/.config"
else
    printf 'CONFIG_BACKLIGHT_TB371FC_KTZ8866=m\n' >> "$OUT/.config"
    echo "appended fresh line"
fi
grep -n 'TB371FC_KTZ8866' "$OUT/.config"

export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$SRC" || exit 1
make O="$OUT" olddefconfig >/dev/null 2>&1
echo "olddefconfig rc=$?"
echo "-- after olddefconfig --"
grep -n 'TB371FC_KTZ8866' "$OUT/.config"

if ! grep -q '^CONFIG_BACKLIGHT_TB371FC_KTZ8866=m' "$OUT/.config"; then
    echo "CONFIG_STILL_REJECTED -- deps unmet, aborting"
    echo DONE
    exit 2
fi

echo
echo "== 4. build the single module dir =="
make O="$OUT" -j16 M=drivers/video/backlight modules
echo "module build rc=$?"

echo
echo "== 5. verify =="
KO="$OUT/drivers/video/backlight/tb371fc-ktz8866.ko"
ls -l "$KO" || true
sha256sum "$KO" 2>/dev/null || true
strings "$KO" 2>/dev/null | grep -m1 vermagic || true
echo DONE
