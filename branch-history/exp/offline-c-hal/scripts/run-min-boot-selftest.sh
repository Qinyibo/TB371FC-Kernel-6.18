#!/bin/bash
# Convenience wrapper: run the candidate self-test from the workspace root.
set -euo pipefail
cd /mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-c-hal
bash scripts/test-min-boot-candidate.sh "$@"
