#!/bin/sh
SRC=/root/ack61865
ls -la "$SRC/drivers/net/wireless/ath/ath11k/wow.c" "$SRC/drivers/net/wireless/ath/ath11k/pci.c" 2>&1 || ls -la /root/ack-10a.KE7rGK 2>&1
echo "=== wow.c 335-445 ==="
sed -n '335,445p' "$SRC/drivers/net/wireless/ath/ath11k/wow.c" 2>/dev/null || true
echo "=== wow.c 655-730 ==="
sed -n '655,730p' "$SRC/drivers/net/wireless/ath/ath11k/wow.c" 2>/dev/null || true
echo "=== wow.c 830-999 ==="
sed -n '830,999p' "$SRC/drivers/net/wireless/ath/ath11k/wow.c" 2>/dev/null || true
echo "=== pci.c suspend/resume/wakeup ==="
grep -nE 'wakeup|irq_wake|suspend|resume|wow' "$SRC/drivers/net/wireless/ath/ath11k/pci.c" 2>/dev/null | head -60 || true
echo "=== mhi.c / core.c rx_decap_mode ==="
grep -rn 'rx_decap_mode' "$SRC/drivers/net/wireless/ath/ath11k/" 2>/dev/null | head -30 || true
