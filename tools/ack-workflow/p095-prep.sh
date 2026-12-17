#!/bin/bash
# Assemble the test-095 (ACK 6.18.65) payload from the verified 094 payload.
set -euo pipefail

B=/var/tmp/tb371fc-los23-local-20261128
RUN=$B/local-test-095-ack
SRC094=$B/local-test-094-wdt-clamp
ACKOUT=/var/tmp/ack-61865-build/out
ACKSRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
STD_DTB=/var/tmp/verify-090/rd/payload/board.dtb
GENCPIO=/var/tmp/tb371fc-adreno-20261128-ubuntu/m2-adreno/out/usr/gen_init_cpio
HELPERS=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/scripts
REPACK=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/repack-initramfs.py

KTZ_KO=$ACKSRC/drivers/video/backlight/tb371fc-ktz8866.ko
SDHCI_KO=$ACKOUT/drivers/mmc/host/sdhci-msm.ko
PANEL_KO=$ACKOUT/drivers/gpu/drm/panel/panel-novatek-nt36523.ko
STRINGS_TMP=/tmp/p095-strings.txt

first_of() { strings "$1" > "$STRINGS_TMP" 2>/dev/null || true; grep -m1 -F "$2" "$STRINGS_TMP" || true; }

test -d "$SRC094/payload"
rm -rf "$RUN"
mkdir -p "$RUN"
cp -a "$SRC094/payload" "$RUN/payload"
cd "$RUN"

echo "== 1. swap kernel Image =="
cp -- "$ACKOUT/arch/arm64/boot/Image" payload/Image
sha256sum payload/Image
echo "-- ARM64 header --"
python3 - payload/Image <<'PY'
import struct, sys
h = open(sys.argv[1], 'rb').read(64)
assert h[56:60] == b'ARMd', 'not an uncompressed ARM64 Image'
off, size, flags = struct.unpack_from('<QQQ', h, 8)
print(f'image_size={size} flags={flags} page_size_bits={flags & 7} (2 = 4 KiB, little endian)')
PY
first_of payload/Image 'Linux version'

echo
echo "== 2. restore standard watchdog DTB (no timeout-sec) =="
cp -- "$STD_DTB" payload/board.dtb
sha256sum payload/board.dtb
echo -n 'timeout-sec: '
fdtget -t x payload/board.dtb /soc@0/watchdog@17c10000 timeout-sec 2>/dev/null || echo 'absent (standard 30 s default)'

echo
echo "== 3. replace the three initramfs modules with ACK builds =="
python3 "$REPACK" "$SRC094/payload/initramfs.cpio.gz" "$GENCPIO" payload/initramfs.cpio.gz \
    --replace /bin/sdhci-msm.ko="$SDHCI_KO" \
    --replace /bin/tb371fc-ktz8866.ko="$KTZ_KO" \
    --replace /bin/panel-novatek-nt36523.ko="$PANEL_KO"
sha256sum payload/initramfs.cpio.gz

echo
echo "== 4. SHA256SUMS =="
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS; cat SHA256SUMS)

echo
echo "== 5. payload verification (kexec load window, memory map, DSI, USB) =="
TB371FC_SOURCE_DISPLAY=tianma python3 "$HELPERS/verify-tb371fc-linux618-source.py" \
    payload/Image payload/board.dtb payload/memory-audit.json --display tianma

echo
echo "== 6. module signature + CRC compatibility =="
grep -E '^CONFIG_MODULE_SIG|^CONFIG_MODVERSIONS|^CONFIG_MODULE_COMPRESS|^CONFIG_MODULE_FORCE_LOAD' "$ACKOUT/.config" || true
for ko in "$SDHCI_KO" "$KTZ_KO" "$PANEL_KO"; do
    echo "--- $(basename "$ko") ---"
    first_of "$ko" 'vermagic='
done
echo "-- spot-check CRCs: module vs kernel Module.symvers --"
checkcrc() {
    local ko=$1 sym=$2 mod k
    mod=$(modprobe --dump-modversions "$ko" 2>/dev/null | awk -v s="$sym" '$2==s {print $1; exit}')
    k=$(awk -v s="$sym" '$2==s {print $1; exit}' "$ACKOUT/Module.symvers")
    printf '%-34s module=%-12s kernel=%-12s %s\n' "$sym" "${mod:-n/a}" "${k:-n/a}" \
        "$([ -n "${mod:-}" ] && [ -n "${k:-}" ] && [ "$mod" = "$k" ] && echo MATCH || echo '-')"
}
checkcrc "$KTZ_KO" regmap_write
checkcrc "$KTZ_KO" regmap_multi_reg_write
checkcrc "$KTZ_KO" devm_backlight_device_register
checkcrc "$KTZ_KO" usleep_range_state
checkcrc "$SDHCI_KO" sdhci_add_host

echo
echo "== 7. payload inventory =="
ls -l payload
echo DONE
