#!/usr/bin/env bash
set -euo pipefail
KOUT=/var/tmp/tb371fc-sync-full-build/out
LLVM_BIN=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin
WDIR=/var/tmp/tb371fc-smb5-ro
rm -rf "$WDIR" && mkdir -p "$WDIR"
cp /mnt/d/capture/TB371FC-A16-PD-OFFLINE/tools/power/pm8150b-live/tb371fc_smb5_ro_extended.c "$WDIR/"
cat > "$WDIR/Makefile" <<'EOF'
obj-m += tb371fc_smb5_ro_extended.o
EOF
PATH="$LLVM_BIN:$PATH" make -C "$KOUT" M="$WDIR" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules
cp "$WDIR/tb371fc_smb5_ro_extended.ko" /mnt/c/Users/<HOSTUSER>/.gemini/antigravity/brain/b627741f-03c8-4bcf-be59-1dbb7a492eb0/scratch/tb371fc_smb5_ro_extended.ko
ls -la "$WDIR/tb371fc_smb5_ro_extended.ko"
