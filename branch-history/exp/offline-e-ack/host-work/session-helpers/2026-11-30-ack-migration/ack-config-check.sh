#!/usr/bin/env bash
# Config-level ACK 6.18.65 vs stable 6.18.64 (TB371FC effective config) comparison.
# Read-only w.r.t. the working tree: all outputs land in /var/tmp/tb371fc-ack17-config-check.
set -euo pipefail
ack=/var/tmp/tb371fc-ack17-lts-c22205f
base=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/out/.config
work=/var/tmp/tb371fc-ack17-config-check
mkdir -p "$work"

echo "== ack tree: $(sed -n 's/^SUBLEVEL = //p' "$ack/Makefile")"
echo "== stable config: $base"

# 1) official ACK config
mkdir -p "$work/gki"
if [ ! -s "$work/gki.config" ]; then
    make -C "$ack" O="$work/gki" ARCH=arm64 gki_defconfig >"$work/gki-defconfig.log" 2>&1
    cp "$work/gki/.config" "$work/gki.config"
fi
echo "gki_defconfig: $(grep -c '^CONFIG_' "$work/gki.config") symbols set, CONFIG_ANDROID=$(
    grep -E '^CONFIG_ANDROID=' "$work/gki.config" || echo MISSING)"

# 2) our effective 6.18.64 config transplanted onto the ACK tree
mkdir -p "$work/cfg"
cp "$base" "$work/cfg/.config"
make -C "$ack" O="$work/cfg" ARCH=arm64 olddefconfig >"$work/transplanted-olddefconfig.log" 2>&1
"$ack/scripts/diffconfig" "$base" "$work/cfg/.config" >"$work/stable-to-ack.config.delta"
"$ack/scripts/diffconfig" "$work/gki.config" "$work/cfg/.config" >"$work/gki-to-ours.config.delta"
echo "== delta lines stable->ack: $(wc -l <"$work/stable-to-ack.config.delta")"
echo "== delta lines gki->ours:   $(wc -l <"$work/gki-to-ours.config.delta")"

# 3) Android-facing symbols after the transplant
{
    echo "symbol	stable_6.18.64	ack_after_olddefconfig	ack_gki"
    for s in ANDROID ANDROID_BINDER_IPC ANDROID_BINDERFS ANDROID_BINDER_IPC_RUST ASHMEM \
             MEMFD_CREATE MEMFD_ASHMEM_SHIM SHMEM RUST DMABUF_HEAPS DMABUF_HEAPS_SYSTEM \
             DMABUF_HEAPS_CMA DMABUF_HEAPS_QCOM DMABUF_HEAPS_DEFERRED_FREE PSTORE PSTORE_RAM \
             PSTORE_CONSOLE PSTORE_PMSG WATCHDOG WATCHDOG_CORE WATCHDOG_HANDLE_BOOT_ENABLED \
             ANDROID_VENDOR_HOOKS ANDROID_KABI_RESERVE ANDROID_DEBUG_SYMBOLS \
             SECURITY_SELINUX DEFAULT_SECURITY_SELINUX DEFAULT_SECURITY_DAC LSM \
             ANDROID_SIMPLE_LM KUNIT DEBUG_INFO_BTF MODVERSIONS MODULE_SIG \
             ANDROID_KABI_USE_EXTENDED_KMI TRIM_NONLISTED_KMI; do
        g() { sed -n "s/^\(CONFIG_$1=\)//p" "$2" 2>/dev/null | head -1; }
        st=$(grep -E "^(CONFIG_$s=|# CONFIG_$s is not set)" "$base" | head -1)
        nw=$(grep -E "^(CONFIG_$s=|# CONFIG_$s is not set)" "$work/cfg/.config" | head -1)
        gk=$(grep -E "^(CONFIG_$s=|# CONFIG_$s is not set)" "$work/gki.config" | head -1)
        echo "$s	${st:-<absent>}	${nw:-<absent>}	${gk:-<absent>}"
    done
} >"$work/android-symbols.tsv"
cat "$work/android-symbols.tsv"
