#!/usr/bin/env bash
set -euo pipefail

B123=/var/tmp/tb371fc-los23-local-20261128/local-test-123-60hz
B132=/var/tmp/tb371fc-los23-local-20261128/local-test-132-base
PACK=/mnt/c/Users/Administrator/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/pack-test.sh

rm -rf "$B132"
cp -a "$B123" "$B132"

python3 - "$B132/payload/cmdline" << 'PY'
import sys, pathlib
p = pathlib.Path(sys.argv[1])
tokens = p.read_text().strip().split()
drop_exact = {'nohz=off', 'csdlock_debug=1', 'trace_buf_size=32K'}
out = []
for tok in tokens:
    if tok in drop_exact or tok.startswith('trace_event='):
        continue
    if tok == 'panic=10':
        out.append('panic=1')
    else:
        out.append(tok)

for add in ('audit=0', 'sysctl.kernel.hardlockup_panic=1', 'sysctl.kernel.softlockup_panic=1'):
    if add not in out:
        out.append(add)

assert 'panic=1' in out
assert 'nohz=off' not in out
assert 'csdlock_debug=1' not in out
assert not any(t.startswith('trace_event=') for t in out)
assert 'trace_buf_size=32K' not in out
assert 'cpuidle.off=1' in out and 'cpufreq.off=1' in out
p.write_text(' '.join(out) + '\n')
PY

echo "=== VERIFY UNCHANGED IMAGE & INITRAMFS ==="
IMG_SHA=$(sha256sum "$B132/payload/Image" | awk '{print $1}')
echo "Image sha256=$IMG_SHA"
[ "$IMG_SHA" = "4aaa7a38ac8500d57b44919612366e7c25f2d3a160d7066c38cae162822b1211" ] || { echo "ERROR: Image mismatch"; exit 1; }

IR123=$(sha256sum "$B123/payload/initramfs.cpio.gz" | awk '{print $1}')
IR132=$(sha256sum "$B132/payload/initramfs.cpio.gz" | awk '{print $1}')
echo "initramfs B123=$IR123"
echo "initramfs B132=$IR132"
[ "$IR123" = "$IR132" ] || { echo "ERROR: initramfs mismatch"; exit 1; }

echo "=== CMDLINE DIFF ==="
diff -u "$B123/payload/cmdline" "$B132/payload/cmdline" || true

echo "=== PACK TEST-132-CLEAN-CMDLINE-PANIC ==="
bash "$PACK" 132-clean-cmdline-panic "$B132"
OUT_IMG=/mnt/d/capture/test-132-clean-cmdline-panic-img/tb371fc-android16-firststage.img
ls -lh "$OUT_IMG"
STAT_SZ=$(stat -c %s "$OUT_IMG")
echo "Image bytes=$STAT_SZ (limit 104857600)"
[ "$STAT_SZ" -lt 104857600 ] || { echo "ERROR: image >= 0x6400000"; exit 1; }
sha256sum "$OUT_IMG"
