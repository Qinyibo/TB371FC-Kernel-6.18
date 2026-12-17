#!/bin/sh
# Verify whether the 084 USB composite change is present in the 087/090 payload.
B=/var/tmp/tb371fc-los23-local-20261128
OUT=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/evidence/los23/test-090-dpu/init-composite-check.txt
mkdir -p "$(dirname "$OUT")"
: > "$OUT"

for tag in local-test-087-sd-audit-off local-test-084-sd-usb-composite local-test-090-dpu-fix; do
    p="$B/$tag/payload/initramfs.cpio.gz"
    echo "== $tag ==" >> "$OUT"
    if [ ! -f "$p" ]; then echo "missing $p" >> "$OUT"; continue; fi
    ls -l "$p" >> "$OUT"
    sha256sum "$p" >> "$OUT"
    d=$(mktemp -d)
    ( cd "$d" && zcat "$p" | cpio -id --quiet init 2>/dev/null )
    if [ -f "$d/init" ]; then
        echo "init sha256: $(sha256sum "$d/init" | cut -d' ' -f1)  size=$(stat -c %s "$d/init")" >> "$OUT"
        echo "-- gadget class lines --" >> "$OUT"
        grep -n "02/02/01\|ef/02/01\|device_class\|bDeviceClass\|0x0?2.*0x0?2" "$d/init" >> "$OUT" 2>&1 | head -20
        echo "-- composite hints --" >> "$OUT"
        grep -n "composite\|configfs\|UDC\|idProduct\|idVendor" "$d/init" >> "$OUT" 2>&1 | head -20
    else
        echo "no init in payload" >> "$OUT"
    fi
    rm -rf "$d"
    echo >> "$OUT"
done
echo DONE >> "$OUT"
