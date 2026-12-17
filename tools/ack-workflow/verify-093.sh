#!/bin/sh
IMG=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/outputs/tb371fc-linux618-android16/local-test-093-dtb-wdt20/tb371fc-android16-firststage.img
w=$(mktemp -d)
python3 -B /var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py --boot_img "$IMG" --out "$w" >/dev/null 2>&1
echo "unpack rc=$?"
ls -l "$w" | head -6
cd "$w" || exit 1
mkdir rd && cd rd || exit 1
zcat ../ramdisk | cpio -id --quiet 2>/dev/null
echo "payload/board.dtb: $(sha256sum payload/board.dtb 2>/dev/null | cut -d' ' -f1)"
echo "payload/Image    : $(sha256sum payload/Image 2>/dev/null | cut -d' ' -f1)"
echo "timeout-sec      : $(fdtget -t x payload/board.dtb /soc@0/watchdog timeout-sec 2>&1)"
echo "watchdog props   : $(fdtget -p payload/board.dtb /soc@0/watchdog 2>&1 | tr '\n' ' ')"
cd /
rm -rf "$w"
