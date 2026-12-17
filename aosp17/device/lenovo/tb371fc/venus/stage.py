#!/usr/bin/env python3
"""Stage the vendor variant of AOSP 17's V4L2 store from Soong outputs."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
SYSTEM = {"libEGL.so", "libbinder_ndk.so", "libc.so", "libdl.so", "liblog.so",
          "libm.so", "libmediandk.so", "libnativewindow.so", "libsync.so",
          "libvndksupport.so"}


def readelf(path, arg):
    return subprocess.check_output(["llvm-readelf", arg, path], text=True)


def collect(top, product):
    service = product / "vendor/bin/hw/android.hardware.media.c2-default-service"
    libs = {p.name: p for p in (product / "vendor/lib64").glob("*.so")}
    # These four modules are scoped to a Soong namespace. Their installed
    # variants are not present under PRODUCT_OUT on this pinned build graph.
    tree = top / "out/soong/.intermediates/external/v4l2_codec2"
    for so in tree.glob("*/*/android_vendor_arm64_armv8-a_shared/*.so"):
        if so.name in libs:
            raise ValueError(f"ambiguous library {so.name}")
        libs[so.name] = so
    files = {}
    public = set()
    pending = [service]
    while pending:
        f = pending.pop()
        if f.name in files:
            continue
        h = readelf(f, "-h")
        if "AArch64" not in h or "ELF64" not in h:
            raise ValueError(f"wrong ABI {f}")
        d = readelf(f, "-d")
        if re.search(r"\((?:RPATH|RUNPATH)\)", d):
            raise ValueError(f"build path {f}")
        files[f.name] = f
        for name in re.findall(r"\(NEEDED\).*?\[(.*?)\]", d):
            if name in SYSTEM:
                public.add(name)
            else:
                pending.append(libs[name])
    if public != SYSTEM:
        raise ValueError(public)
    policy = "android.hardware.media.c2-default-seccomp_policy"
    files[policy] = product / "vendor/etc/seccomp_policy" / policy
    return files


def main():
    p = argparse.ArgumentParser()
    p.add_argument("top", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    files = collect(args.top, args.top / "out/target/product/tb371fc")
    manifest = "".join(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {name}\n"
                       for name, f in sorted(files.items()))
    if manifest != (HERE / "inputs.sha256").read_text():
        raise ValueError("unexpected Codec2 build inputs")
    args.output.mkdir()
    for name, f in files.items():
        shutil.copyfile(f, args.output / name)
    print(len(files), "pinned files,", sum(f.stat().st_size for f in files.values()), "bytes")


if __name__ == "__main__":
    main()
