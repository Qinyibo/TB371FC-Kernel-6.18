#!/usr/bin/env python3
"""Verify the WLAN module ABI against built-in and dependency module exports."""

import argparse
from pathlib import Path
import subprocess


def module_rows(option, ko):
    return subprocess.check_output(["modprobe", option, ko], text=True).splitlines()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("built_in_symvers", type=Path)
    parser.add_argument("wlan", type=Path, help="test/wlan directory staged by the runtime tool")
    args = parser.parse_args()

    symbols = {}
    for line in args.built_in_symvers.read_text().splitlines():
        crc, symbol, module, *_ = line.split()
        symbols[symbol] = (int(crc, 16), module)
    release = (args.wlan / "kernel.release").read_text().strip()
    count = 0
    for name in (args.wlan / "modules.load").read_text().splitlines():
        ko = args.wlan / "modules" / name
        version = subprocess.check_output(["modinfo", "-F", "vermagic", ko],
                                          text=True).split()[0]
        if version != release:
            raise SystemExit(f"{name}: expected {release}, got {version}")
        dependencies = module_rows("--show-modversions", ko)
        if not dependencies:
            raise SystemExit(f"{name}: missing modversions")
        for entry in dependencies:
            crc, symbol = entry.split()
            expected = symbols.get(symbol)
            if expected is None or expected[0] != int(crc, 16):
                raise SystemExit(f"{name}: {symbol} wants {crc}, available {expected}")

        sections = subprocess.check_output(["readelf", "-SW", ko], text=True)
        if " __ksymtab " in sections:
            for entry in module_rows("--show-exports", ko):
                crc, symbol = entry.split()
                if symbol in symbols:
                    raise SystemExit(f"{name}: duplicate export {symbol}")
                symbols[symbol] = (int(crc, 16), name)
        print(f"{name}: {len(dependencies)} CRCs verified")
        count += len(dependencies)
    print(f"Total: {count} symbol CRCs verified in load order")


if __name__ == "__main__":
    main()
