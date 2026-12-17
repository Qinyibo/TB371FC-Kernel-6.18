#!/bin/bash
SRC=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "=== ktz source files ==="
ls -la "$SRC/drivers/video/backlight/" | grep -i ktz
echo "=== Kconfig entries ==="
grep -n -i 'ktz' "$SRC/drivers/video/backlight/Kconfig"
echo "=== Makefile entries ==="
grep -n -i 'ktz' "$SRC/drivers/video/backlight/Makefile"
echo "=== .config in src ==="
grep -n -i 'ktz' "$SRC/.config" || echo "(none)"
echo "=== .config in out ==="
grep -n -i 'ktz' /var/tmp/ack-61865-build/out/.config || echo "(none)"
echo "=== out ktz files ==="
find /var/tmp/ack-61865-build/out -iname '*ktz*' 2>/dev/null || echo "(none)"
echo "=== build log for ktz mentions ==="
grep -n -i 'ktz' /var/tmp/ack-61865-build/logs/*.log 2>/dev/null | head -30 || echo "(none)"
