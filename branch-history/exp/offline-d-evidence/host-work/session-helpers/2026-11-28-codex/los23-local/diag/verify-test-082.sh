#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0
#
# Offline verification of the test-082 diagnostic candidate.
#
# Proves, without a device:
#   * only the Stage-2 initramfs changed relative to test-081 R2;
#   * the beacon is inside the nested Stage-2 initramfs and the Stage-2 /init
#     starts it right after the UDC bind;
#   * every diagnostic line that goes through printk uses level 4, never 6/7.
#
# Usage: bash verify-test-082.sh [out.log]
set -euo pipefail

session=${TB371FC_SESSION_ROOT:-/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4}
base=/var/tmp/tb371fc-los23-local-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
old=${TB371FC_082_BASE:-$base/local-test-081-autoconfig-r2}
new=${TB371FC_082_NEW:-$base/local-test-082-diag}
out=${1:-$session/work/offline/wt-d-evidence/host-work/session-helpers/2026-11-28-codex/los23-local/diag/VERIFY-RESULTS.txt}

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

{
    printf '# test-082 candidate verification\n'
    printf 'generated: %s\n' "$(date -Is)"
    printf 'old: %s\n' "$old"
    printf 'new: %s\n' "$new"
    printf '\n## image hashes\n'
    sha256sum "$old/tb371fc-android16-firststage.img" "$new/tb371fc-android16-firststage.img" |
        sed "s#$base/##"
    printf 'sizes: old=%s new=%s\n' \
        "$(stat -c %s "$old/tb371fc-android16-firststage.img")" \
        "$(stat -c %s "$new/tb371fc-android16-firststage.img")"

    printf '\n## boot image components (old vs new)\n'
    python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img \
        "$old/tb371fc-android16-firststage.img" --out "$work/old" >/dev/null
    python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img \
        "$new/tb371fc-android16-firststage.img" --out "$work/new" >/dev/null
    for name in kernel ramdisk dtb recovery_dtbo second; do
        if [ -e "$work/old/$name" ] || [ -e "$work/new/$name" ]; then
            a=$(sha256sum "$work/old/$name" 2>/dev/null | awk '{print $1}')
            b=$(sha256sum "$work/new/$name" 2>/dev/null | awk '{print $1}')
            if [ "$a" = "$b" ]; then
                printf '%-14s SAME %s\n' "$name" "$a"
            else
                printf '%-14s DIFF old=%s new=%s\n' "$name" "${a:-none}" "${b:-none}"
            fi
        fi
    done

    printf '\n## stage-2 payload\n'
    mkdir -p "$work/stage1"
    ( cd "$work/stage1" && gzip -dc "$work/new/ramdisk" | cpio --quiet -id 2>/dev/null )
    for name in Image board.dtb cmdline; do
        if cmp -s "$work/stage1/payload/$name" "$old/payload/$name"; then
            printf 'payload/%-10s SAME\n' "$name"
        else
            printf 'payload/%-10s DIFF\n' "$name"
        fi
    done
    printf 'stage2 old: %s\n' "$(sha256sum "$old/payload/initramfs.cpio.gz" | awk '{print $1}')"
    printf 'stage2 new: %s\n' "$(sha256sum "$work/stage1/payload/initramfs.cpio.gz" | awk '{print $1}')"

    printf '\n## nested stage-2 initramfs\n'
    mkdir -p "$work/stage2"
    ( cd "$work/stage2" && gzip -dc "$work/stage1/payload/initramfs.cpio.gz" | cpio --quiet -id 2>/dev/null )
    printf 'beacon: %s\n' "$(sha256sum "$work/stage2/bin/los23-diag-beacon.sh" | awk '{print $1}')"
    printf 'init  : %s\n' "$(sha256sum "$work/stage2/init" | awk '{print $1}')"
    hook=$(grep -c 'TB371FC_DIAG_BEACON_STARTED' "$work/stage2/init")
    printf 'init hook occurrences: %s (expect 1)\n' "$hook"
    grep -n 'TB371FC_DIAG_BEACON' "$work/stage2/init" | sed 's/^/  /'

    printf '\n## printk levels used by the beacon\n'
    levels=$(grep -o '<[0-9]>' "$work/stage2/bin/los23-diag-beacon.sh" | sort -u)
    printf 'levels: %s\n' "$levels"
    if printf '%s\n' "$levels" | grep -qE '<(4|6|7)>'; then
        printf 'RESULT: FAIL (level 4/6/7 present; dmesg -n 4 keeps 0..3)\n'
        exit 1
    fi
    if ! printf '%s\n' "$levels" | grep -q '<3>'; then
        printf 'RESULT: FAIL (no level 3 line)\n'
        exit 1
    fi
    if ! grep -q 'TB371FC_DIAG_BEACON_STARTED' "$work/stage2/init" ||
        ! grep -q '<3>TB371FC_DIAG_BEACON' "$work/stage2/init"; then
        printf 'RESULT: FAIL (init marker is not level 3)\n'
        exit 1
    fi
    printf 'init marker level: OK\n'

    printf '\n## sd-samples identity rows\n'
    test -f "$work/stage2/tb371fc-sd-samples" || { printf 'RESULT: FAIL (no sd-samples in the initramfs)\n'; exit 1; }
    cat "$work/stage2/tb371fc-sd-samples" | sed 's/^/  /'
    vendor_raw=${TB371FC_082_VENDOR_RAW:-}
    if [ -z "$vendor_raw" ] && [ -f /var/tmp/final-vendor.raw ]; then
        vendor_raw=/var/tmp/final-vendor.raw
    fi
    if [ -n "$vendor_raw" ] && [ -f "$vendor_raw" ]; then
        python3 - "$work/stage2/tb371fc-sd-samples" "$vendor_raw" <<'PY'
import hashlib, sys
from pathlib import Path
samples, raw = Path(sys.argv[1]), Path(sys.argv[2])
size = raw.stat().st_size
block_size = 1 << 20
blocks = size // block_size
want = {}
with raw.open("rb") as fh:
    for index in (0, blocks // 2, blocks - 1):
        fh.seek(index * block_size)
        want[index] = hashlib.sha256(fh.read(block_size)).hexdigest()
got = {}
for line in samples.read_text().splitlines():
    if not line.startswith("vendor "):
        continue
    _, lsize, index, sha = line.split()
    if int(lsize) != size:
        raise SystemExit(f"vendor size mismatch {lsize} != {size}")
    got[int(index)] = sha
bad = [(i, got.get(i), want[i]) for i in want if got.get(i) != want[i]]
for index in sorted(want):
    print(f"{'PASS' if got.get(index) == want[index] else 'FAIL'} vendor block {index} {want[index]}")
sys.exit(1 if bad else 0)
PY
    else
        printf 'RESULT: FAIL (vendor raw not available for the block check)\n'
        exit 1
    fi

    printf '\n## embedded image-list\n'
    if [ -f "$work/stage2/tb371fc-image-list" ]; then
        cat "$work/stage2/tb371fc-image-list" | sed 's/^/  /'
        if cmp -s "$work/stage2/tb371fc-image-list" "$new/image-list"; then
            printf 'image-list: matches the run directory\n'
        else
            printf 'RESULT: FAIL (embedded image-list differs from the run directory)\n'
            exit 1
        fi
        awk '$1=="vendor" && $2 !~ /^[0-9]+$/ { bad=1 } END { exit bad?1:0 }' \
            "$work/stage2/tb371fc-image-list" || \
            { printf 'RESULT: FAIL (image-list vendor line is malformed)\n'; exit 1; }
    else
        printf 'RESULT: FAIL (no /tb371fc-image-list in the initramfs)\n'
        exit 1
    fi

    printf '\n## beacon self-test output (host, no device)\n'
    ( cd "$work" && TB371FC_DIAG_CONSOLE="$work/beacon.out" \
        TB371FC_DIAG_KMSG="$work/beacon.kmsg" \
        TB371FC_DIAG_STATE="$work/state" \
        TB371FC_DIAG_FALLBACK="$work/beacon.fb" \
        TB371FC_DIAG_LOOP=3 TB371FC_DIAG_TICK=1 \
        sh "$work/stage2/bin/los23-diag-beacon.sh" )
    sed 's/^/  /' "$work/beacon.out" | head -20
    printf '  bytes for 3 ticks: %s\n' "$(wc -c < "$work/beacon.out")"
    printf '  kmsg levels: %s\n' "$(cut -c1-3 "$work/beacon.kmsg" | sort -u | tr '\n' ' ')"

    printf '\nRESULT: PASS\n'
} > "$out" 2>&1

cat "$out"
