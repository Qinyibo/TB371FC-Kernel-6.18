#!/bin/bash
set -u
IMG="/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/w02/boot-K2-W02-e3380fad.img"
echo "=== FIND KERNEL / BOOT TOOLS IN WSL ==="
find /root /opt /home /work /tmp /srv -maxdepth 4 \( -name "qcom-wdt.c" -o -name "unpack_bootimg*" -o -name "tb371fc*.dts*" -o -name "Image.gz" -o -name "vmlinux" \) 2>/dev/null | head -n 40
echo "=== BOOT IMG HEADER (python) ==="
python3 - "$IMG" <<'PY'
import struct, sys
p = sys.argv[1]
with open(p, 'rb') as f:
    h = f.read(4096)
magic = h[:8]
print("magic:", magic)
ksz, rsz, os_ver, hdr_sz = struct.unpack_from('<IIII', h, 8)
res = struct.unpack_from('<IIII', h, 24)
hdr_ver = struct.unpack_from('<I', h, 40)[0]
cmd = h[44:44+1536].split(b'\0', 1)[0].decode('utf8', 'replace')
print(f"hdr_ver={hdr_ver} hdr_sz={hdr_sz} kernel_sz={ksz} ramdisk_sz={rsz} os_ver=0x{os_ver:x} res={res}")
print("cmdline:", cmd)
# v3/v4: page=4096
off_k = 4096
with open(p, 'rb') as f:
    f.seek(off_k)
    khead = f.read(64)
print("kernel head hex:", khead[:32].hex())
if khead[:2] == b'\x1f\x8b':
    import gzip, io
    f = open(p, 'rb'); f.seek(off_k); kb = f.read(ksz); f.close()
    raw = gzip.decompress(kb)
    print("gzip decompressed Image size:", len(raw), "magic:", raw[56:60])
    # ARM64 Image header: text_offset @8, image_size @16, flags @24
    to, isz, fl = struct.unpack_from('<QQQ', raw, 8)
    print(f"ARM64 text_offset=0x{to:x} image_size=0x{isz:x} flags=0x{fl:x}")
    # Check appended DTB after raw Image
    if isz < len(raw):
        tail = raw[isz:isz+16]
        print("tail after Image:", tail.hex())
# Also inspect ramdisk off
off_r = 4096 + ((ksz + 4095) // 4096) * 4096
with open(p, 'rb') as f:
    f.seek(off_r)
    rhead = f.read(16)
print(f"ramdisk off=0x{off_r:x} head={rhead.hex()}")
# Bootconfig or v4 signature?
off_end = off_r + ((rsz + 4095) // 4096) * 4096
print(f"end_of_v3=0x{off_end:x} filesize=0x{__import__('os').path.getsize(p):x}")
PY
echo "=== CHECK /mnt/e KERNEL SOURCES ==="
ls -la /mnt/e/TB371FC-Repair-1219/TB371FC-Kernel-Evolution /mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/w02 2>/dev/null | head -n 40
