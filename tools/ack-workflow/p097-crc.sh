#!/bin/bash
set -u
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
ACKOUT=/var/tmp/ack-61865-build/out
echo "=== Image ==="
ls -l "$ACKOUT/arch/arm64/boot/Image"
sha256sum "$ACKOUT/arch/arm64/boot/Image"
python3 - "$ACKOUT/arch/arm64/boot/Image" <<'PY'
import struct, sys
h = open(sys.argv[1], 'rb').read(64)
print('magic', h[56:60].decode(), 'image_size', struct.unpack_from('<Q', h, 16)[0],
      'flags', struct.unpack_from('<Q', h, 24)[0])
PY
echo
echo "=== signing config ==="
grep -E '^CONFIG_MODULE_SIG|^CONFIG_MODVERSIONS' "$ACKOUT/.config" || echo "(no module signing options = unsigned modules accepted)"
echo
check() {
    ko=$1
    echo "--- $(basename "$ko") ---"
    ls -l "$ko" | awk '{print "size", $5}'
    sha256sum "$ko" | awk '{print "sha256", $1}'
    strings "$ko" | grep -m1 '^vermagic' || true
    n=$(modprobe --dump-modversions "$ko" 2>/dev/null | wc -l)
    echo "modversions entries: $n"
    bad=0; tot=0
    while read -r crc sym; do
        k=$(awk -v s="$sym" '$2==s {print $1; exit}' "$ACKOUT/Module.symvers")
        tot=$((tot+1))
        if [ -n "$k" ] && [ "$crc" != "$k" ]; then
            echo "  CRC MISMATCH $sym module=$crc kernel=$k"; bad=$((bad+1))
        fi
    done < <(modprobe --dump-modversions "$ko" 2>/dev/null | awk '{print $1, $2}')
    echo "checked=$tot mismatches=$bad"
}
check "$ACKSRC/drivers/mmc/host/sdhci-msm.ko"
check "$ACKSRC/drivers/video/backlight/tb371fc-ktz8866.ko"
check "$ACKSRC/drivers/gpu/drm/panel/panel-novatek-nt36523.ko"
echo
echo "=== unresolved symbols not present in the kernel? ==="
for ko in "$ACKSRC/drivers/mmc/host/sdhci-msm.ko" \
          "$ACKSRC/drivers/video/backlight/tb371fc-ktz8866.ko" \
          "$ACKSRC/drivers/gpu/drm/panel/panel-novatek-nt36523.ko"; do
    miss=0
    while read -r sym; do
        if ! grep -q "\b$sym\b" "$ACKOUT/Module.symvers" 2>/dev/null; then
            # built-in vmlinux symbols are fine too
            if ! grep -q "\b$sym\b" "$ACKOUT/System.map" 2>/dev/null; then
                echo "  $(basename "$ko"): NOT FOUND $sym"; miss=$((miss+1))
            fi
        fi
    done < <(nm -u "$ko" 2>/dev/null | awk '{print $2}')
    echo "$(basename "$ko"): unresolved-not-in-kernel=$miss"
done
echo DONE
