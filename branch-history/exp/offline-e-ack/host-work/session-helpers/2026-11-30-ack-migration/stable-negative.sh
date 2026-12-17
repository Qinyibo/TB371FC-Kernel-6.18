#!/usr/bin/env bash
# Negative checks on the Linux stable 6.18.64 build tree for ACK-only knobs.
set -u
src=/var/tmp/tb371fc-evolution-6.18.64/source
echo "tree: $src"
sed -n '1,4p' "$src/Makefile"
for pat in DPM_WATCHDOG ANDROID_VENDOR_HOOKS ANDROID_WRAPFD ZRAM_ANDROID_IOCTL ANDROID_DEBUG_KINFO MEMFD_ASHMEM_SHIM CONFIG_ASHMEM SHMEM_FL_MEMFD; do
    hits=$(grep -rl "$pat" --include=Kconfig --include=Makefile --include='*.c' --include='*.h' --include='*.rs' "$src" 2>/dev/null | head -3)
    if [ -n "$hits" ]; then
        echo "HIT  $pat: $hits"
    else
        echo "NONE $pat"
    fi
done
echo "--- staging/android dir:"
ls "$src/drivers/staging/android" 2>&1 | head -5
echo "--- binder files:"
ls "$src/drivers/android" | head -10
echo "--- android binder Kconfig rust:"
grep -n "BINDER_IPC_RUST" -A3 "$src/drivers/android/Kconfig" 2>/dev/null | head -10
