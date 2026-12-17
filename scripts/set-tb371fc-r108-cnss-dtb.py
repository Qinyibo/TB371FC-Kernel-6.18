#!/usr/bin/env python3
"""Disable CNSS by FDT property in the three archived R108 board variants."""

import argparse
from pathlib import Path
import struct
import subprocess
import tempfile


CNSS = "/soc/qcom,cnss-qca6390@b0000000"


def configure(bundle):
    output = bytearray()
    with tempfile.TemporaryDirectory() as directory:
        tree = Path(directory) / "board.dtb"
        for _ in range(3):
            if len(bundle) < 40:
                raise ValueError("Truncated R108 FDT bundle")
            magic, size = struct.unpack_from(">II", bundle)
            if magic != 0xd00dfeed or not 40 <= size <= len(bundle):
                raise ValueError("Invalid R108 FDT extent")
            tree.write_bytes(bundle[:size])
            bundle = bundle[size:]
            binding = subprocess.check_output(["fdtget", "-ts", tree, CNSS, "compatible"], text=True)
            if binding.strip() != "qcom,cnss-qca6390":
                raise ValueError("Unexpected CNSS binding")
            subprocess.run(["fdtput", "-ts", tree, CNSS, "status", "disabled"], check=True)
            status = subprocess.check_output(["fdtget", "-ts", tree, CNSS, "status"], text=True)
            if status.strip() != "disabled":
                raise ValueError("CNSS status readback failed")
            output.extend(tree.read_bytes())
    return output + bundle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    configured = configure(args.input.read_bytes())
    with args.output.open("xb") as stream:
        stream.write(configured)


if __name__ == "__main__":
    main()
