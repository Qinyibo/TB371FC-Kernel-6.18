set -euo pipefail
base=/var/tmp/tb371fc-tianma-20261128-codex
for ((tick=0; tick<120; tick++)); do
    if grep -aq '^BUILD_ONLY:' "$base/build-r2.log"; then
        exec bash /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/pack-tianma.sh
    fi
    if tail -8 "$base/build-r2.log" | grep -aEq 'Error [1-9]|Traceback'; then
        tail -25 "$base/build-r2.log"
        exit 1
    fi
    sleep 5
done
exit 124