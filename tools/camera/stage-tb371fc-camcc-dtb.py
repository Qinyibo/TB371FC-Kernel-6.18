#!/usr/bin/env python3
"""Build an offline CAMCC-only DTB diagnostic from an exact TB371FC boot image."""
import argparse
import difflib
import hashlib
from pathlib import Path
import struct
import subprocess
import tempfile

CAMCC = "/soc@0/clock-controller@ad00000"
CAMSS = "/soc@0/camss@ac6a000"
CCI = ("/soc@0/cci@ac4f000", "/soc@0/cci@ac50000")


def call(*args):
    return subprocess.check_output(args, text=True).strip()


def extract_dtb(data):
    if data[:8] != b"ANDROID!" or len(data) < 1660:
        raise ValueError("not an Android boot image")
    u32 = lambda off: struct.unpack_from("<I", data, off)[0]
    kernel, ramdisk, second, page, version = (u32(i) for i in (8, 16, 24, 36, 40))
    recovery = u32(1632)
    if page != 4096 or version != 2 or not kernel or not ramdisk or second or recovery:
        raise ValueError("unexpected Android boot v2 component layout")
    align = lambda n: (n + page - 1) // page * page
    off = page + align(kernel) + align(ramdisk)
    length = u32(1648)
    dtb = data[off:off + length]
    if len(dtb) < 40 or len(dtb) != length or struct.unpack_from(">II", dtb) != (0xd00dfeed, length):
        raise ValueError("DTB structure or size mismatch")
    return dtb


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("boot", type=Path)
    p.add_argument("output_dtb", type=Path)
    p.add_argument("--boot-sha256", required=True)
    args = p.parse_args()
    if args.output_dtb.suffix != ".dtb" or args.output_dtb.exists():
        p.error("output must be a new .dtb file; this tool does not create boot images")
    data = args.boot.read_bytes()
    if hashlib.sha256(data).hexdigest() != args.boot_sha256.lower():
        p.error("unexpected boot SHA-256")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "image.dtb"
        path.write_bytes(extract_dtb(data))
        prop = lambda node, key: call("fdtget", "-t", "s", str(path), node, key)
        if "lenovo,tb371fc" not in prop("/", "compatible").split():
            p.error("DTB is not TB371FC")
        if "qcom,sm8250-camcc" not in prop(CAMCC, "compatible").split():
            p.error("unexpected clock controller")
        for node in (CAMCC, CAMSS, *CCI):
            if prop(node, "status") != "disabled":
                p.error(f"initial diagnostic requires {node} disabled")
        if not call("fdtget", "-t", "x", str(path), CAMCC, "power-domains"):
            p.error("CAMCC power domain is not described")
        before = call("dtc", "-q", "-I", "dtb", "-O", "dts", str(path)).splitlines()
        call("fdtput", "-t", "s", str(path), CAMCC, "status", "okay")
        if prop(CAMCC, "status") != "okay":
            raise ValueError("CAMCC status did not change")
        if any(prop(node, "status") != "disabled" for node in (CAMSS, *CCI)):
            raise ValueError("refusing enabled CAMSS or CCI")
        after = call("dtc", "-q", "-I", "dtb", "-O", "dts", str(path)).splitlines()
        # Ignore property ordering, but require exactly one value to change.
        diff = list(difflib.ndiff(before, after))
        contents = [x.strip() for x in diff if x.startswith(("- ", "+ "))]
        if sorted(x[2:].strip() for x in contents) != ['status = "disabled";', 'status = "okay";']:
            raise ValueError("unexpected change elsewhere in DTB")
        result = path.read_bytes()
    with args.output_dtb.open("xb") as f:
        f.write(result)
    print("OFFLINE_ONLY", hashlib.sha256(result).hexdigest(), args.output_dtb)


if __name__ == "__main__":
    main()
