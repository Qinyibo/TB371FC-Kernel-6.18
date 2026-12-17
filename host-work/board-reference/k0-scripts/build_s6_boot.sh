#!/usr/bin/env bash
set -euo pipefail

cp '/mnt/d/TB371FC-s6/wt/evidence/20261119-s6-high-refresh-performance/patches/vivo_rsc_compat.c' /root/k0/work/r108-src/drivers/soc/qcom/vivo_rsc_compat.c
python3 '/mnt/d/TB371FC-s6/wt/evidence/20261119-s6-high-refresh-performance/patches/apply_s6_v2_patches.py'

export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_USER=tb371fc-offline
export KBUILD_BUILD_HOST=r108-force-rek-keyboard-bias-wake-idle-ab
export KBUILD_BUILD_VERSION=50
export KBUILD_BUILD_TIMESTAMP='Tue Nov 10 2026 21:00:00 +0800'

tree=/root/k0/work/r108-src
out=/root/k0/work/r108-out2
flags="-Wno-error -Wno-error=strict-prototypes -Wno-error=implicit-int -Wno-error=incompatible-pointer-types -Wno-error=date-time -include $tree/drivers/staging/fw-api/fw/p226_compat.h"

make -C "$tree" -j12 O="$out" ARCH=arm64 CC=clang \
  CLANG_TRIPLE=aarch64-linux-gnu- CROSS_COMPILE=aarch64-linux-gnu- \
  AS=aarch64-linux-gnu-as LOCALVERSION= KCFLAGS="$flags" \
  DYNAMIC_SINGLE_CHIP=qca6390 Image

echo "=== SYMVERS DIFF CHECK ==="
diff -u <(sort /root/k0/archived.Module.symvers) <(sort "$out/Module.symvers") | head -20
wc -l /root/k0/archived.Module.symvers "$out/Module.symvers"

cd /root/k0/orig_boot
cp "$out/arch/arm64/boot/Image" kernel
/root/k0/ref/magiskboot repack '/mnt/d/TB371FC-work/releases/boot-originos-v42-clean.img' boot-originos-v42-s6-opt-v2.img
dd if=/dev/zero bs=1M count=96 of=boot-s6-v2-padded.img 2>/dev/null
dd if=boot-originos-v42-s6-opt-v2.img of=boot-s6-v2-padded.img conv=notrunc 2>/dev/null
cp boot-s6-v2-padded.img '/mnt/d/TB371FC-work/releases/boot-originos-v42-s6-opt-v2.img'
ls -la '/mnt/d/TB371FC-work/releases/boot-originos-v42-s6-opt-v2.img'
sha256sum '/mnt/d/TB371FC-work/releases/boot-originos-v42-s6-opt-v2.img'
