#!/usr/bin/env bash
set -u
R=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work/TB371FC-Kernel-Evolution
echo "=== remote ==="
git -C "$R" remote -v | head -2
echo
echo "=== fetch ==="
git -C "$R" fetch origin --quiet 2>&1 | head -3 || echo "(fetch failed)"
echo
echo "=== review/offline-round1 ==="
git -C "$R" log --oneline -5 origin/review/offline-round1 2>/dev/null || echo "(no remote branch)"
echo
echo "=== exp/offline-d-evidence ==="
git -C "$R" log --oneline -3 origin/exp/offline-d-evidence 2>/dev/null
echo
echo "=== evidence layout on review branch ==="
git -C "$R" ls-tree --name-only origin/review/offline-round1 2>/dev/null | head -20
echo "--- work/offline ---"
git -C "$R" ls-tree --name-only origin/review/offline-round1:work/offline 2>/dev/null | head -20
echo "--- wt-review/evidence/los23 (last 12) ---"
git -C "$R" ls-tree --name-only origin/review/offline-round1:work/offline/wt-review/evidence/los23 2>/dev/null | tail -12
