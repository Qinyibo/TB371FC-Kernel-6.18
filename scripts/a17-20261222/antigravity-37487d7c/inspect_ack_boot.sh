#!/bin/bash
set -u
IMG="/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/w02/boot-K2-W02-e3380fad.img"
echo "=== PARSE BOOT IMG V2 HEADER ==="
python3 - "$IMG" <<'PY'
import struct, sys, os
with open(sys.argv[1], 'rb') as f:
    b = f.read(4096)
magic = b[:8]
(ksz, kaddr, rsz, raddr, ssz, saddr, tags, pgsz, hvar, osver) = struct.unpack_from('<10I', b, 8)
name = b[48:64].split(b'\0',1)[0]
cmd1 = b[64:576].split(b'\0',1)[0].decode('utf8','replace')
# v2 fields at offset 1632 (after id[32]=576..608, extra_cmd[1024]=608..1632)
cmd2 = b[608:1632].split(b'\0',1)[0].decode('utf8','replace')
rec_sz, rec_off, hsz, dtb_sz, dtb_addr = struct.unpack_from('<IQIIQ', b, 1632)
print(f"magic={magic} hdr_ver={hvar} hdr_sz={hsz} pgsz={pgsz}")
print(f"kernel: sz={ksz} addr=0x{kaddr:x}")
print(f"ramdisk: sz={rsz} addr=0x{raddr:x}")
print(f"second: sz={ssz} addr=0x{saddr:x} tags=0x{tags:x}")
print(f"recovery_dtbo: sz={rec_sz} off=0x{rec_off:x} dtb: sz={dtb_sz} addr=0x{dtb_addr:x}")
print("name:", name)
print("cmd1:", cmd1)
print("cmd2:", cmd2)
PY

echo "=== CHECK KERNEL / RAMDISK CONTENTS (init, load order) ==="
python3 - "$IMG" <<'PY'
import struct, sys, gzip, io, subprocess
with open(sys.argv[1], 'rb') as f:
    hdr = f.read(4096)
ksz, _, rsz, _, ssz, _, _, pgsz = struct.unpack_from('<8I', hdr, 8)
off_k = pgsz
off_r = off_k + ((ksz + pgsz - 1) // pgsz) * pgsz
with open(sys.argv[1], 'rb') as f:
    f.seek(off_r); rb = f.read(rsz)
raw = gzip.decompress(rb) if rb[:2] == b'\x1f\x8b' else rb
open('/tmp/w02_ramdisk.cpio', 'wb').write(raw)
print("ramdisk cpio size:", len(raw))
PY
rm -rf /tmp/w02_rd && mkdir -p /tmp/w02_rd && (cd /tmp/w02_rd && cpio -idmu < /tmp/w02_ramdisk.cpio 2>/dev/null)
ls -la /tmp/w02_rd /tmp/w02_rd/lib/modules/ 2>/dev/null | head -n 45
if [ -f /tmp/w02_rd/init ]; then file /tmp/w02_rd/init; fi
if [ -f /tmp/w02_rd/lib/modules/modules.load ]; then cat /tmp/w02_rd/lib/modules/modules.load | head -n 30; fi
echo "=== CHECK /tmp/w02_rd/init*.rc or scripts ==="
find /tmp/w02_rd -maxdepth 3 -type f ! -name "*.ko"

echo "=== SEARCH /root/ack61865 FOR pon-bootloader & arm_at_probe ==="
grep -rn "pon-bootloader\|pon_bootloader\|arm_at_probe" /root/ack61865/drivers /root/ack61865/kernel /root/ack61865/arch/arm64 2>/dev/null | head -n 30

echo "=== CHECK DTB ramoops, watchdog, reboot, spmi, psci, pwrkey ==="
if command -v dtc >/dev/null; then
    dtc -I dtb -O dts /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/w02/board-wake.dtb 2>/dev/null > /tmp/w02.dts
    grep -n -A 15 -E "ramoops|watchdog@|power-on@|psci|qcom,pon|reboot-mode|ktz8866" /tmp/w02.dts | head -n 100
fi
