#!/bin/sh
grep -E "CONFIG_(RODATA_FULL|DEBUG_RODATA|DEBUG_SET_MODULE|PSTORE)" /root/ack-net.A9YKhA/build/out/.config
cat /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w08xray2-build/kbuild.log | tail -n 30
echo "=== CHECK NONCACHED / DCACHE HELPERS ==="
grep -n "dcache_inval_poc" /root/ack-net.A9YKhA/build/src/arch/arm64/include/asm/cacheflush.h
grep -n "pgprot_writecombine\|pgprot_noncached" /root/ack-net.A9YKhA/build/src/arch/arm64/include/asm/pgtable.h | head -n 10
echo "=== CHECK kernel_restart in reboot.c ==="
grep -n -A 25 "^void kernel_restart(" /root/ack-net.A9YKhA/build/src/kernel/reboot.c
echo "=== CHECK if sde54 write fails under W08-XRAY2? (no, worked on W08-XRAY!) ==="
grep -n "reboot: W08_" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w07_rbt_r01.txt