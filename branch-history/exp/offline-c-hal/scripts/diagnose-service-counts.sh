#!/bin/bash
# Recompute every service count from the raw extract and print the arithmetic.
# Read-only.
set -euo pipefail
cd /mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-c-hal
EV=evidence/hal-inventory-2026-11-30

echo "== rc files scanned =="
awk -F'\t' 'NR>2 && $1 ~ /^etc\/init/ {print $1}' "$EV/vendor-extract.tsv" | sort -u | wc -l

echo "== service declarations (rows in extract) =="
awk -F'\t' 'NR>2 && $1 ~ /^etc\/init/ && $2 != "" {n++} END{print n}' "$EV/vendor-extract.tsv"

echo "== unique non-empty service names =="
awk -F'\t' 'NR>2 && $1 ~ /^etc\/init/ && $2 != "" {print $2}' "$EV/vendor-extract.tsv" | sort -u | wc -l

echo "== rows in service-index.tsv (minus header) =="
echo $(( $(wc -l < "$EV/service-index.tsv") - 1 ))

echo "== rows in service-index.tsv with an EMPTY service field =="
awk -F'\t' 'NR>1 && $1 == "" {n++} END{print n+0}' "$EV/service-index.tsv"

echo "== duplicate declarations (name appears in >1 rc) =="
awk -F'\t' 'NR>2 && $1 ~ /^etc\/init/ && $2 != "" {print $2}' "$EV/vendor-extract.tsv" | sort | uniq -d | tr '\n' ' '; echo
awk -F'\t' 'NR>2 && $1 ~ /^etc\/init/ && $2 != "" {print $2}' "$EV/vendor-extract.tsv" | sort | uniq -d | wc -l

echo
echo "== rows in service-tiers.tsv (minus header) =="
echo $(( $(wc -l < "$EV/service-tiers.tsv") - 1 ))

echo "== tier-counts.txt arithmetic =="
awk -F'|' '/^\| T[0-9]/ {gsub(/ /,"",$3); s+=$3; printf "%s=%s ", $2, $3} END{printf "sum=%d\n", s}' "$EV/tier-counts.txt"

echo
echo "== numbers asserted in HAL-INVENTORY.md =="
grep -n "204\|203\|206" HAL-INVENTORY.md | grep -vE '^\s*$' | grep -E '204 个|204 行|206 个|203' || true
