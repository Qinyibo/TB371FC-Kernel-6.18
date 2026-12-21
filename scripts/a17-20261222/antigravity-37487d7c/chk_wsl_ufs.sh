#!/bin/sh
N=/root/ack-net.A9YKhA
echo "=== CONFIG ==="
grep -E '^CONFIG_(ARM64_ERRATUM|ARM64_WORKAROUND|SCSI_UFS|UFS_|ARM_SMMU|QCOM_SMMU|PAGE_POISON|DEBUG_PAGEALLOC|INIT_ON_|DMA_|SWIOTLB|IOMMU_|QCOM_LLCC|QCOM_RPMH|ARM_QCOM_CPUFREQ|CPU_FREQ_DEFAULT|CRYPTO_LZ4)' "$N/build/out/.config" | head -n 90
echo "=== ufs-qcom.c dma/quirks/sm8250 ==="
grep -n -E 'DMA|CAP_|QUIRK|dma_coherent|hba->quirks|MCQ|clkgate|clkscale|auto_hibern8|sm8250|coherent' "$N/build/src/drivers/ufs/host/ufs-qcom.c" | head -n 60
echo "=== arm-smmu-qcom.c sm8250 ==="
grep -n -B 2 -A 10 'sm8250' "$N/build/src/drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c" 2>/dev/null | head -n 50
echo "=== sm8250.dtsi iommu@15000000 dma-coherent ==="
sed -n '5875,5980p' "$N/build/src/arch/arm64/boot/dts/qcom/sm8250.dtsi" | grep -E 'dma-|compatible|iommu|stream|qcom'
echo "=== tb371fc dts in /mnt/e ==="
find /mnt/e/TB371FC-Repair-1219/build-01a291a2-r2 -maxdepth 3 2>/dev/null | head -n 40
echo "=== check high-memory-guard & reserved-mem & kstack upper diffs ==="
grep -rn "high-memory-guard" /root/ /var/tmp/ 2>/dev/null | head -n 10
echo "=== diff N vs live.config (sample) ==="
ls -la "$N/build/network.diff" "$N/build/audit.PncZov" 2>/dev/null
cat "$N/build/network.diff" 2>/dev/null
echo "=== CHECK R01/R07/R15/NORM MODULES ==="
python3 - <<'PY'
import re, pathlib
D = pathlib.Path('/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag')
pats = [
    ('em_c0', r'cpu cpu0: EM:'),
    ('em_c7', r'cpu cpu7: EM:'),
    ('free_initrd', r'Freeing initrd'),
    ('s4a', r'vreg_s4a: Setting'),
    ('l6a', r'vreg_l6a: Setting'),
    ('l18a', r'vreg_l18a: Setting'),
    ('ufs_start', r'ufshcd-qcom 1d84000.ufshc: freq-table'),
    ('scsi_h0', r'scsi host0: ufshcd'),
    ('sda_att', r'\[sda\] Attached'),
    ('init1', r'init first stage started'),
    ('mod_done', r'Loaded 106 kernel modules'),
    ('apr_load', r'Loading module /lib/modules/apr\.ko'),
    ('q6asm_done', r'Loaded kernel module /lib/modules/q6asm-dai\.ko'),
    ('selinux_c', r'Compiling SELinux policy'),
    ('selinux_l', r'Loading SELinux policy'),
]
for fn in ['w07_normal_dmesg.txt', 'w07_rbt_r07.txt', 'w07_rbt_r15.txt', 'w07_rbt_r01.txt', 'w04_sde54_ack_r18.txt']:
    txt = (D / fn).read_text(errors='replace')
    row = [fn[:14].ljust(14)]
    vals = {}
    for k, pat in pats:
        m = re.search(r'\[\s*([0-9.]+)\][^\n]*' + pat, txt)
        vals[k] = float(m.group(1)) if m else None
    def d(a,b): return f'{(vals[b]-vals[a])*1000:.0f}ms' if vals[a] is not None and vals[b] is not None else '-'
    print(f"{fn:22s} s4->l18={d('s4a','l18a'):>6s} ufs={d('ufs_start','scsi_h0'):>6s} sda={d('scsi_h0','sda_att'):>6s} mod={d('init1','mod_done'):>7s} q6={d('apr_load','q6asm_done'):>6s} secilc={d('selinux_c','selinux_l'):>7s}")
PY