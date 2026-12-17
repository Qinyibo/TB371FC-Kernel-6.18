set -euo pipefail
base=/var/tmp/tb371fc-adreno-20261128-ubuntu
workspace=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4
firmware=$workspace/work/TB371FC-Kernel-Evolution-GPU/private-blobs/firmware
destination=$base/firmware-linux618
pin=4ee5122b3f58e4c07951746c4425e2f4f42e860f
mkdir -p "$destination"
cp -- "$firmware/"{a650_gmu.bin,a650_zap.mdt,a650_zap.b00,a650_zap.b01,a650_zap.b02} "$destination/"
curl -fsSL --retry 2 "https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/$pin/qcom/a650_sqe.fw?format=TEXT" |
    base64 -d > "$destination/a650_sqe.fw"
curl -fsSL --retry 2 "https://gitlab.com/kernel-firmware/linux-firmware/-/raw/$pin/qcom/a650_sqe.fw" > "$base/sqe-gitlab.fw"
cmp -- "$destination/a650_sqe.fw" "$base/sqe-gitlab.fw"
python3 - "$firmware/a650_sqe.fw" "$destination/a650_sqe.fw" <<'PY'
from pathlib import Path
from struct import unpack_from
import sys

for name in sys.argv[1:]:
    firmware = Path(name).read_bytes()
    version = unpack_from("<I", firmware, 4)[0] & 0xfff
    print(f"{name}: {len(firmware)} bytes, SQE version 0x{version:03x}")
assert version >= 0x95
PY
cd "$destination"
sha256sum a650*
