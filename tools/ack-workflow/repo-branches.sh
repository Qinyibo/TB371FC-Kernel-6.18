#!/usr/bin/env bash
set -u
R=/mnt/d/TB371FC-Kernel-Evolution
echo "=== branches (local + remote) ==="
git -C "$R" branch -a 2>/dev/null | head -40
echo
echo "=== last 8 commits on current branch ==="
git -C "$R" log --oneline -8 2>/dev/null
echo
echo "=== any branch mentioning review/exp/offline ==="
git -C "$R" branch -a 2>/dev/null | grep -iE 'review|exp|offline' | head -20
echo
echo "=== working tree status (short) ==="
git -C "$R" status --porcelain 2>/dev/null | head -15
echo
echo "=== other candidate repo ==="
R2=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work/TB371FC-Kernel-Evolution
git -C "$R2" branch -a 2>/dev/null | grep -iE 'review|exp|offline' | head -20
echo
echo "=== second repo recent ==="
git -C "$R2" log --oneline -5 2>/dev/null
