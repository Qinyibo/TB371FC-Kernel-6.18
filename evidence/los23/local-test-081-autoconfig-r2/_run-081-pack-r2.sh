#!/usr/bin/env bash
set -euo pipefail
export TB371FC_SESSION_ROOT=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4
export TB371FC_ROLLBACK=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-20/new-chat-6/outputs/tb371fc-overnight-20261128/run-a-001/recovery-original.img
root=/var/tmp/tb371fc-los23-local-20261128
script=$TB371FC_SESSION_ROOT/work/TB371FC-continue/host-work/session-helpers/2026-11-28-codex/los23-local/los23-pack-local.sh
vendor_v2=/mnt/c/Users/<HOSTUSER>/Documents/Codex/deepseek-bridge/workspaces/tb371fc-graphics-vendor/images/vendor-graphics-v2r2.raw
previous=$root/local-test-081-autoconfig
tag=local-test-081-autoconfig-r2
transport=$root/graphics-v2r2-transport
kernel=$root/kernel-memfd-ashmem-r1/out

printf '%s  %s\n' 3c51c02dfe12adeef339173f2b76138c5fd0a76966b5dbb09908fd60b8ad1bc5 "$vendor_v2" | sha256sum -c -
test -f "$script"
test ! -e "$root/$tag"
test ! -e "$TB371FC_SESSION_ROOT/outputs/tb371fc-linux618-android16/$tag"
test ! -e "$transport"

echo "== stage transport =="
mkdir -- "$transport"
cd -- "$transport"
for entry in system.raw system.gz data.raw data.gz; do
    ln -- "$root/graphics-v1-transport/$entry" "$entry"
done
ln -s -- "$vendor_v2" vendor.raw
gzip -n -1 -c vendor.raw > vendor.gz
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
cat images.sha256
cat transport.sizes

export TB371FC_ANDROID_KERNEL=$kernel
export TB371FC_ANDROID_TRANSPORT=$transport
export TB371FC_ANDROID_BOARD_DTB=$previous/readback/board.dtb
export TB371FC_ANDROID_IMAGE_ORDER='data system vendor'
export TB371FC_DIAG_NOHZ_OFF=1 TB371FC_DIAG_CSD=1 TB371FC_DIAG_IPI_TRACE=1
export TB371FC_WATCHDOG_OPEN_TIMEOUT=1120
export TB371FC_ANDROID_WATCHDOG=kernel TB371FC_ANDROID_DEBUG=1 TB371FC_DIAG_CPUIDLE_OFF=1
export TB371FC_DIAG_CPUFREQ_REPORT=1 TB371FC_DIAG_NMI=0 TB371FC_DIAG_CPUFREQ_OFF=1

candidate=$root/$tag
mkdir -- "$candidate"
cp -- "$previous/"{init,guard,receive-cdc,receive-sparse,fstab.first,watchdog-mode,cpufreq-report-mode} "$candidate/"
cp -- "$previous/"{sdhci-msm.ko,tb371fc-ktz8866.ko,panel-novatek-nt36523.ko} "$candidate/"
# keep the already remapped vendor-graphics-v2.raw references from 081 init
test "$(grep -c 'vendor-graphics-v2.raw' "$candidate/init")" = 2
test "$(grep -c 'vendor-graphics-v1.raw' "$candidate/init")" = 0

python3 - "$previous/sd-samples" "$candidate/sd-samples" "$transport/vendor.raw" <<'PY'
from hashlib import file_digest, sha256
from pathlib import Path
import sys
old_samples, new_samples, image = map(Path, sys.argv[1:4])
expected = dict(line.split()[::-1] for line in (image.parent / "images.sha256").read_text().splitlines())
size = image.stat().st_size
block_size = 1 << 20
samples = [line for line in old_samples.read_text().splitlines() if line.startswith("system ")]
if len(samples) != 3:
    raise ValueError("Expected three pinned system samples")
with image.open("rb") as stream:
    if file_digest(stream, "sha256").hexdigest() != expected[image.name]:
        raise ValueError("Vendor image digest differs")
    for index in (0, size // block_size // 2, size // block_size - 1):
        stream.seek(index * block_size)
        data = stream.read(block_size)
        if len(data) != block_size:
            raise ValueError("Short vendor sample")
        samples.append(f"vendor {size} {index} {sha256(data).hexdigest()}")
new_samples.write_text("\n".join(samples) + "\n")
PY

echo "== pack =="
bash "$script" "$tag" pack
out=$TB371FC_SESSION_ROOT/outputs/tb371fc-linux618-android16/$tag
echo '==== candidate ===='
ls -l "$out"
cat "$out/recovery.sha256"
cat "$out/image-list"
cmp "$previous/readback/Image" "$candidate/readback/Image" && echo Image_UNCHANGED
cmp "$previous/readback/board.dtb" "$candidate/readback/board.dtb" && echo DTB_UNCHANGED
cmp "$previous/readback/cmdline" "$candidate/readback/cmdline" && echo CMDLINE_UNCHANGED
echo DONE
