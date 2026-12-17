#!/usr/bin/env bash
set -u
R=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/work/TB371FC-Kernel-Evolution
echo "=== git proxy config ==="
git config --global --get http.proxy || echo "(no global http.proxy)"
git -C "$R" config --get http.proxy || echo "(no repo http.proxy)"
echo
echo "=== proxy env ==="
env | grep -iE '^(http|https|all|no)_proxy' || echo "(none)"
echo
echo "=== windows host reachable? ==="
if [ -r /etc/resolv.conf ]; then grep -m1 nameserver /etc/resolv.conf; fi
HOSTIP=$(ip route 2>/dev/null | awk '/default/ {print $3; exit}')
echo "default gw: ${HOSTIP:-unknown}"
echo
echo "=== try common local proxy ports on the windows host ==="
for p in 7890 7897 10809 1080 8080; do
    timeout 3 bash -c "echo > /dev/tcp/${HOSTIP}/$p" 2>/dev/null && echo "OPEN ${HOSTIP}:$p" || true
done
echo
echo "=== try github through each candidate ==="
for p in 7890 7897 10809; do
    code=$(timeout 8 curl -s -o /dev/null -w '%{http_code}' -x "http://${HOSTIP}:$p" https://github.com 2>/dev/null || echo fail)
    echo "proxy ${HOSTIP}:$p -> $code"
done
echo
echo "=== direct ==="
code=$(timeout 8 curl -s -o /dev/null -w '%{http_code}' https://github.com 2>/dev/null || echo fail)
echo "direct -> $code"
