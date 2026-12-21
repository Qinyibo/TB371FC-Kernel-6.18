echo "=== 1. w09b_maxcpu4_r11 1.33s..1.60s ==="
grep -n -E "^<[0-9]>\[\s*1\.(3[2-9]|4|5[0-8])" /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/w09b_maxcpu4_r11.txt | head -n 90
echo "=== 2. Check ALL 3 bad boots: exact diff of lines between post_initrd and pcie_pre_host ==="
echo "(comparing common driver probes)"
python3 - <<'PY'
import re
for name in ['w09b_r05.txt', 'w09b_r11.txt', 'w09b_maxcpu4_r11.txt']:
    lines = open('/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/hang-diag/' + name, errors='replace').read().splitlines()
    s = next(i for i, l in enumerate(lines) if 'W09B_SNAP[post_initrd]' in l)
    e = next(i for i, l in enumerate(lines) if 'W09B_SNAP[pcie_pre_host]' in l)
    print(f'=== {name} ({e-s} lines) ===')
    for l in lines[s:e+1]:
        if 'Fixed dependency cycle' not in l:
            print(' ', l)
PY