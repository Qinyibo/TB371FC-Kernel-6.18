#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Offline guard for one kernel build and the exact extracted modules to ship.
set -euo pipefail
if [[ $# -ne 5 && $# -ne 6 ]]; then
    echo "usage: $0 kernel_out boot_modules vendor_modules live-buildids.tsv new_output [--require-m3]" >&2
    exit 2
fi
here=$(dirname "$(realpath "$0")")
obj=$(realpath "$1")
out=$(realpath -m "$5")
python3 -B "$here/modules.py" "$obj" "$obj" "$2" "$3" "$4" "$out"
python3 -B "$here/check.py" "$obj/.config" "$out/modules.tsv" "$out/check.tsv" --abi board "${@:6}"
python3 -B "$here/../cpustats/check-vmlinux-btf.py" "$obj/vmlinux"
if [[ ${6-} == --require-m3 ]]; then
    # Check the providers consumed by the A17 loader, including the shipped
    # FUSE module. Its CRC alone does not prove the presence of the sysfs ABI.
    require_symbols() {
        local elf=$1 symbol names
        shift
        names=$(llvm-nm --defined-only --no-sort --format=just-symbols "$elf")
        for symbol in "$@"; do
            if ! grep -Fxq "$symbol" <<<"$names"; then
                printf 'Missing %s in %s\n' "$symbol" "$elf" >&2
                return 1
            fi
        done
        printf 'A17 BPF providers in %s: %s\n' "$elf" "$*"
    }
    require_symbols "$obj/vmlinux" dma_buf_export register_kprobe perf_kprobe_init fuse_prog_ops fuse_verifier_ops
    require_symbols "$3/fuse.ko" bpf_prog_type_fuse_attr bpf_prog_type_fuse_show
fi
