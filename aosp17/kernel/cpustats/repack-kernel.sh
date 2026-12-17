#!/usr/bin/env bash
# Repack a v2 image by replacing only its kernel. No access to a device.
set -euo pipefail
test "$#" -eq 4
base=$(realpath "$1")
kernel=$(realpath "$2")
expect=$3
mkdir "$4"
cd "$4"
printf '%s  %s\n' "$expect" "$base" | sha256sum -c -
gzip -t "$kernel"
unpack_bootimg --boot_img "$base" --out orig --format=mkbootimg > base.args
python3 - "$kernel" <<'PY'
from pathlib import Path
import shlex, subprocess, sys
args = shlex.split(Path("base.args").read_text())
if args[args.index("--header_version")+1] != "2" or args.count("--kernel") != 1:
    sys.exit("require boot v2 with one kernel")
subprocess.run(["mkbootimg", *args, "-o", "replay.img"], check=True)
args[args.index("--kernel")+1] = sys.argv[1]
subprocess.run(["mkbootimg", *args, "-o", "boot.img"], check=True)
PY
cmp replay.img "$base"
test "$(stat -c%s boot.img)" -le 100663296
unpack_bootimg --boot_img boot.img --out verify --format=mkbootimg > check.args
sed 's@verify/@orig/@g' check.args | cmp - base.args
cmp verify/kernel "$kernel"
cmp verify/ramdisk orig/ramdisk
cmp verify/dtb orig/dtb
stat -c '%n %s' boot.img
sha256sum orig/kernel verify/kernel verify/ramdisk verify/dtb boot.img
