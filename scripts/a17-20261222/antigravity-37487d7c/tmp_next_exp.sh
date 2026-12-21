S=/root/ack-net.A9YKhA/build/src
echo "=== 1. Check cmdline & dtb in boot-W09-BISECT ==="
python3 - <<'PY'
import sys, tempfile, pathlib
sys.path[:0] = ['/mnt/e/TB371FC-Repair-1219/build-01a291a2-r2', '/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/handoff/ack']
from boot_pack import unpack
b = pathlib.Path('/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/boot-W09-BISECT-37827706.img')
with tempfile.TemporaryDirectory(dir='/var/tmp') as td:
    opts = unpack(b, pathlib.Path(td)/'o')
    for i in range(0, len(opts), 2):
        print(opts[i], '=', len(opts[i+1]) if opts[i]=='--cmdline' else opts[i+1])
    cl = opts[opts.index('--cmdline')+1]
    print('CMDLINE:', repr(cl))
PY
echo "=== 2. Check qcom_pcie_icc_init & qcom_pcie_host_init_2_7_0 ==="
grep -n -A 25 "static int qcom_pcie_icc_init(" "$S/drivers/pci/controller/dwc/pcie-qcom.c"
echo "=== 3. Check vreg_s4a..l18a in sm8250-kona / dmesg ==="
echo "=== 4. Check w09b_r05.txt 1425-1445 (genpd_pre) and 0.925-1.020 ==="
sed -n '649,697p' /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w09b_r05.txt
echo "=== 5. Check W09B_BCM[0..47] unique changes ==="
grep "W09B_BCM\[" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w09b_r05.txt | awk '{print $6,$7,$8,$9,$10,$11}' | sort | uniq -c
echo "=== 6. Check qcom_smmu_500 dma-coherent in sm8250.dtsi ==="
grep -n -C 5 "dma-coherent" "$S/arch/arm64/boot/dts/qcom/sm8250.dtsi"