#!/usr/bin/env python3
"""Validate the compiled kexec payload against its measured memory map."""

import argparse
import json
from pathlib import Path
import struct
import subprocess


def read_cells(board, node, name):
    result = subprocess.check_output(["fdtget", "-t", "x", board, node, name], text=True)
    return [int(cell, 16) for cell in result.split()]


def read_status(board, node):
    return subprocess.check_output(["fdtget", "-t", "s", board, node, "status"], text=True).strip()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(image, board, audit, display="none"):
    with image.open("rb") as stream:
        header = stream.read(64)
    require(header[56:60] == b"ARMd", "Expected an uncompressed ARM64 Image")
    offset, image_size, flags = struct.unpack_from("<QQQ", header, 8)
    require(image_size >= image.stat().st_size, "ARM64 image_size does not cover the Image")
    require((flags & 7) == 2, "Expected little-endian ARM64 with 4 KiB pages")

    banks = read_cells(board, "/memory@80000000", "reg")
    require(len(banks) % 4 == 0, "Expected pairs of 64-bit RAM address and size")
    ranges = []
    for i in range(0, len(banks), 4):
        addr_hi, addr_lo, size_hi, size_lo = banks[i:i + 4]
        start = addr_hi << 32 | addr_lo
        end = start + (size_hi << 32 | size_lo)
        require(end > start and (not ranges or ranges[-1][1] <= start), "Invalid RAM range order")
        ranges.append((start, end))
    expected = [tuple(int(cell, 16) for cell in pair) for pair in audit["ranges_end_exclusive"]]
    require(ranges == expected, "Generated source memory ranges differ from the audit")
    low = int(audit["kexec_mem_min"], 16)
    high = int(audit["kexec_mem_max_inclusive"], 16) + 1
    require((low, high) == (0xA4000000, 0xAE200000), "Load window differs from the R108 handoff")
    require(any(start <= low < high <= end for start, end in ranges), "Load window outside audited RAM")
    require(offset + image_size < high - low, "ARM64 Image cannot fit in the audited load window")

    soc = "/soc@0"
    tlmm = soc + "/pinctrl@f100000"
    pdc = soc + "/interrupt-controller@b220000"
    reserve = read_cells(board, tlmm, "gpio-reserved-ranges")
    pdc_handle = read_cells(board, pdc, "phandle")
    if audit.get("tlmm_profile") == "legacy":
        require(reserve == [0, 180], "Candidate A must match the v37 GPIO mask")
        props = subprocess.check_output(["fdtget", "-p", board, tlmm], text=True).split()
        require("wakeup-parent" not in props, "Candidate A must match v37 TLMM wakeup routing")
    else:
        require(reserve == [28, 4], "TLMM must reserve GPIO28–31")
        require(read_cells(board, tlmm, "wakeup-parent") == pdc_handle, "TLMM wakeup parent must be the PDC")
    spmi = read_cells(board, soc + "/spmi@c440000", "interrupts-extended")
    require(spmi == [pdc_handle[0], 1, 1], "Unexpected SPMI diagnostic trigger")
    reset = read_cells(board, soc + "/ufshc@1d84000", "reset-gpios")
    require(reset == [*read_cells(board, tlmm, "phandle"), 180, 1], "Expected active-low GPIO180 reset")
    if audit.get("unattended"):
        fb = "/chosen/framebuffer@9c000000"
        require(read_cells(board, fb, "reg") == [0, 0x9c000000, 0, 0x78c000], "Unexpected framebuffer extent")
        require([read_cells(board, fb, name) for name in ("width", "height", "stride")] ==
                [[2944], [672], [11776]], "Unexpected framebuffer geometry")
    if audit.get("pon_bootloader"):
        require(read_cells(board, soc + "/spmi@c440000/pmic@0/pon@800", "mode-bootloader") == [2],
                "Unexpected Qualcomm PON reboot reason")
    for node in ("ufshc@1d84000", "phy@1d87000"):
        require(read_status(board, f"{soc}/{node}") == "okay", f"{node} must be enabled")
    for node in ("clock-controller@abf0000", "clock-controller@ad00000"):
        require(read_status(board, f"{soc}/{node}") == "disabled", f"{node} must be disabled")
    dispcc = f"{soc}/clock-controller@af00000"
    require(read_status(board, dispcc) == ("okay" if display == "tianma" else "disabled"),
            "Unexpected display clock controller status")
    if display == "tianma":
        require(read_status(board, "/chosen/framebuffer@9c000000") == "disabled",
                "Native display must own the framebuffer")
        mdss = f"{soc}/display-subsystem@ae00000"
        for node in ("", "/dsi@ae94000", "/phy@ae94400", "/dsi@ae96000", "/phy@ae96400"):
            require(read_status(board, mdss + node) == "okay", f"{mdss}{node} must be enabled")
        panel = mdss + "/dsi@ae94000/panel@0"
        compatible = subprocess.check_output(["fdtget", "-t", "s", board, panel, "compatible"], text=True)
        require(compatible.split() == ["lenovo,tb371fc-tianma-nt36532", "novatek,nt36523"],
                "Expected the Tianma NT36532 panel")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("board", type=Path)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--display", choices=("none", "tianma"), default="none")
    args = parser.parse_args()
    verify(args.image, args.board, json.loads(args.audit.read_text()), args.display)
    print("Verified ARM64 Image header, full RAM audit, TLMM, SPMI and UFS wiring.")


if __name__ == "__main__":
    main()
