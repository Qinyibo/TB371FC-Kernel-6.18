#!/usr/bin/env bash
set -euo pipefail
KOUT=/var/tmp/tb371fc-sync-full-build/out
LLVM_BIN=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin
SCRATCH=/mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch
WDIR=/var/tmp/tb371fc-torch-oot
rm -rf "$WDIR" && mkdir -p "$WDIR"

# Compile tb371fc-torch-only.dtso into aligned C header
dtc -@ -I dts -O dtb -o "$WDIR/tb371fc_torch.dtbo" /mnt/d/capture/TB371FC-A16-TORCH-OFFLINE/tb371fc-torch-only.dtso
python3 - "$WDIR/tb371fc_torch.dtbo" "$WDIR/tb371fc_torch_dtbo.h" <<'PY'
import sys
data = open(sys.argv[1], 'rb').read()
with open(sys.argv[2], 'w') as f:
    f.write('static const u8 tb371fc_torch_dtbo[] __aligned(8) = {\n')
    for i in range(0, len(data), 12):
        chunk = data[i:i+12]
        f.write('    ' + ', '.join(f'0x{b:02x}' for b in chunk) + ',\n')
    f.write('};\n')
    f.write(f'static const u32 tb371fc_torch_dtbo_len = {len(data)}U;\n')
PY

cp "$SCRATCH/tb371fc_torch.c" "$WDIR/"
cat > "$WDIR/Makefile" <<'EOF'
obj-m += tb371fc_torch.o
EOF

PATH="$LLVM_BIN:$PATH" make -C "$KOUT" M="$WDIR" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules
cp "$WDIR/tb371fc_torch.ko" "$SCRATCH/tb371fc_torch.ko"
ls -la "$WDIR/tb371fc_torch.ko"
