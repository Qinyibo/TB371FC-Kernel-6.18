#!/usr/bin/env bash
set -u
echo "=== git repos under common roots (branch + remote) ==="
for root in /root /var/tmp /home /mnt/d /mnt/c/Users/<HOSTUSER>/Documents/Codex; do
    [ -d "$root" ] || continue
    find "$root" -maxdepth 6 -name .git -type d 2>/dev/null | while read -r g; do
        r=$(dirname "$g")
        b=$(git -C "$r" branch --show-current 2>/dev/null)
        u=$(git -C "$r" remote get-url origin 2>/dev/null || echo '-')
        case "$u" in
            *tb371fc*|*TB371FC*|*spinel*) echo "MATCH $r  [$b]  $u" ;;
        esac
    done
done | head -20

echo
echo "=== any repo whose branches contain offline-round1 / offline-d-evidence ==="
for root in /root /var/tmp /home /mnt/d; do
    [ -d "$root" ] || continue
    find "$root" -maxdepth 6 -name .git -type d 2>/dev/null | while read -r g; do
        r=$(dirname "$g")
        if git -C "$r" branch -a 2>/dev/null | grep -q 'offline-round1\|offline-d-evidence'; then
            echo "FOUND $r"
            git -C "$r" branch -a | head -8
        fi
    done
done | head -30
