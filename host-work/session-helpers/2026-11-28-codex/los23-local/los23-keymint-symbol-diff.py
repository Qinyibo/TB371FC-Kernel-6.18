#!/usr/bin/env python3
"""Find KeyMint strong imports available in the SDK only, relative to VNDK 30."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def symbols(path, flag):
    lines = subprocess.check_output(["llvm-nm-21", "-D", "--format=posix", flag, path], text=True)
    return {line.split()[0].partition("@")[0] for line in lines.splitlines()
            if len(line.split()) >= 2 and (flag != "--undefined-only" or line.split()[1] == "U")}


arguments = ArgumentParser(description=__doc__)
arguments.add_argument("vendor_tree", type=Path, help="unpacked KeyMint test vendor")
arguments.add_argument("vndk30", type=Path, help="directory containing extracted VNDK 30 libraries")
arguments.add_argument("sdk_vendor", type=Path, help="matching SDK 36 vendor ext4 image")
args = arguments.parse_args()
tree = args.vendor_tree
private = sorted((tree / "lib64/tb371fc-soft-security").glob("*.so"))
vndk = sorted(args.vndk30.glob("*.so"))
if not private or not vndk or not args.sdk_vendor.is_file():
    arguments.error("missing KeyMint private libraries, VNDK 30 libraries, or SDK vendor image")
old_symbols = set().union(*(symbols(path, "--defined-only") for path in private + vndk))
required = {path.name: symbols(path, "--undefined-only") - old_symbols
            for path in [tree / "bin/hw/android.hardware.security.keymint-service", *private]}
with TemporaryDirectory() as temp:
    for old in vndk:
        sdk_lib = Path(temp) / old.name
        subprocess.run(["debugfs", "-R", f"dump /lib64/{old.name} {sdk_lib}",
                        args.sdk_vendor], check=True, capture_output=True)
        if not sdk_lib.exists():
            continue
        sdk_symbols = symbols(sdk_lib, "--defined-only")
        for consumer, undefined in required.items():
            for name in sorted(undefined & sdk_symbols):
                print(consumer, old.name, name)
