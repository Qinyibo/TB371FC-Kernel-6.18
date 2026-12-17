#!/bin/sh
# Bring our backlight driver into the ACK tree and build just that module.
set -u
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
OURSRC=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
LOG=/var/tmp/ack-61865-build/logs/module-ktz8866.log
: > "$LOG"

echo "== our Kconfig symbol ==" >> "$LOG"
grep -n -B2 -A6 'tb371fc-ktz8866\|TB371FC_KTZ8866\|KTZ8866' "$OURSRC/drivers/video/backlight/Kconfig" >> "$LOG" 2>&1
grep -n 'ktz8866' "$OURSRC/drivers/video/backlight/Makefile" >> "$LOG" 2>&1

echo >> "$LOG"
echo "== copy driver ==" >> "$LOG"
cp -v "$OURSRC/drivers/video/backlight/tb371fc-ktz8866.c" "$ACKSRC/drivers/video/backlight/" >> "$LOG" 2>&1

echo >> "$LOG"
echo "== wire Makefile ==" >> "$LOG"
if ! grep -q 'tb371fc-ktz8866' "$ACKSRC/drivers/video/backlight/Makefile"; then
    printf 'obj-$(CONFIG_BACKLIGHT_TB371FC_KTZ8866) += tb371fc-ktz8866.o\n' >> "$ACKSRC/drivers/video/backlight/Makefile"
    echo "Makefile line appended" >> "$LOG"
else
    echo "Makefile already has it" >> "$LOG"
fi

echo >> "$LOG"
echo "== wire Kconfig ==" >> "$LOG"
if ! grep -q 'TB371FC_KTZ8866' "$ACKSRC/drivers/video/backlight/Kconfig"; then
    cat >> "$ACKSRC/drivers/video/backlight/Kconfig" <<'EOF'

config BACKLIGHT_TB371FC_KTZ8866
	tristate "Kinetic KTZ8866 backlight (TB371FC board)"
	depends on I2C && BACKLIGHT_CLASS_DEVICE
	help
	  Backlight driver for the KTZ8866 controller as wired on the
	  TB371FC (spinel) board.  Ported from the device tree patch set.
EOF
    echo "Kconfig entry appended" >> "$LOG"
else
    echo "Kconfig already has it" >> "$LOG"
fi

echo >> "$LOG"
echo "== enable in config ==" >> "$LOG"
scripts/config --file "$ACKOUT/.config" -e BACKLIGHT_TB371FC_KTZ8866 2>>"$LOG" || \
    sed -i 's/^# CONFIG_BACKLIGHT_TB371FC_KTZ8866 is not set/CONFIG_BACKLIGHT_TB371FC_KTZ8866=m/' "$ACKOUT/.config"
grep -n 'TB371FC_KTZ8866' "$ACKOUT/.config" >> "$LOG" 2>&1

echo >> "$LOG"
echo "== build the module ==" >> "$LOG"
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd "$ACKSRC" || exit 1
make O="$ACKOUT" olddefconfig >> "$LOG" 2>&1
echo "olddefconfig rc=$?" >> "$LOG"
grep -n 'TB371FC_KTZ8866' "$ACKOUT/.config" >> "$LOG" 2>&1
make O="$ACKOUT" -j16 modules >> "$LOG" 2>&1
echo "modules rc=$?" >> "$LOG"
ls -l "$ACKOUT/drivers/video/backlight/tb371fc-ktz8866.ko" >> "$LOG" 2>&1
sha256sum "$ACKOUT/drivers/video/backlight/tb371fc-ktz8866.ko" >> "$LOG" 2>&1
strings "$ACKOUT/drivers/video/backlight/tb371fc-ktz8866.ko" 2>/dev/null | grep -m1 vermagic >> "$LOG" 2>&1
echo DONE >> "$LOG"
