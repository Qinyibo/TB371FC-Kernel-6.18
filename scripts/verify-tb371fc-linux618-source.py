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


def read_string(board, node, name):
    return subprocess.check_output(["fdtget", "-t", "s", board, node, name], text=True).strip()


def read_status(board, node):
    return read_string(board, node, "status")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(image, board, audit, display="none", adreno=False, wlan=False, touch=False):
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
    usb = f"{soc}/usb@a6f8800"
    require(read_status(board, usb) == "okay" and read_status(board, f"{soc}/phy@88e3000") == "okay",
            "Expected the primary USB controller and USB2 PHY to be enabled")
    dwc3 = f"{usb}/usb@a600000"
    require(read_string(board, dwc3, "dr_mode") == "peripheral" and
            read_string(board, dwc3, "maximum-speed") == "high-speed",
            "Expected primary USB2 peripheral mode for CDC")
    for node in ("clock-controller@abf0000", "clock-controller@ad00000"):
        require(read_status(board, f"{soc}/{node}") == "disabled", f"{node} must be disabled")
    if adreno:
        require(display == "tianma", "Adreno requires the full Tianma profile")
        gpu = f"{soc}/gpu@3d00000"
        gmu = f"{soc}/gmu@3d6a000"
        require(read_status(board, gpu) == read_status(board, gmu) == "okay",
                "Expected the Adreno GPU and GMU to be enabled")
        zap = f"{gpu}/zap-shader"
        require(read_string(board, zap, "firmware-name") ==
                "qcom/sm8250/lenovo/tb371fc/a650_zap.mdt", "Unexpected Adreno ZAP firmware")
        require(read_cells(board, zap, "memory-region") ==
                read_cells(board, "/reserved-memory/memory@8681a000", "phandle"),
                "Adreno ZAP must use its SM8250 reserved memory")
    if wlan:
        pcie = f"{soc}/pcie@1c00000"
        require(read_status(board, pcie) == "okay" and
                read_status(board, f"{soc}/phy@1c06000") == "okay", "Expected PCIe0 host and PHY")
        require(read_string(board, f"{pcie}/pcie@0/wifi@0", "compatible") == "pci17cb,1101",
                "Expected the QCA6390 PCIe endpoint")
        require(read_cells(board, "/qca6390-pmu", "wlan-enable-gpios") ==
                [*read_cells(board, tlmm, "phandle"), 20, 0], "Expected GPIO20 WLAN enable")
    dispcc = f"{soc}/clock-controller@af00000"
    if touch:
        bus = f"{soc}/geniqup@8c0000/spi@880000"
        node = f"{bus}/touchscreen@0"
        require(display == "tianma" and read_status(board, bus) == "okay",
                "Expected the enabled Tianma touch SPI bus")
        require(read_string(board, node, "compatible") == "novatek,NVT-ts-spi" and
                read_string(board, node, "firmware-name") == "novatek_ts_tm_fw_6.bin",
                "Expected the matching OEM Tianma touch firmware")
        tlmm_handle = read_cells(board, tlmm, "phandle")
        require(read_cells(board, node, "reset-gpios") == [*tlmm_handle, 56, 1] and
                read_cells(board, node, "irq-gpios") == [*tlmm_handle, 68, 0],
                "Unexpected Tianma touch reset or interrupt wiring")
    require(read_status(board, dispcc) == ("okay" if display == "tianma" else "disabled"),
            "Unexpected display clock controller status")
    if display == "tianma":
        require(sum(end - start for start, end in ranges) == audit["usable_bytes"] and
                audit["memory_source"] == "runtime_fdt_and_iomem",
                "Expected the full measured RAM map for Tianma")
        require(read_status(board, "/chosen/framebuffer@9c000000") == "disabled",
                "Native display must own the framebuffer")
        mdss = f"{soc}/display-subsystem@ae00000"
        for node in ("", "/dsi@ae94000", "/phy@ae94400", "/dsi@ae96000", "/phy@ae96400"):
            require(read_status(board, mdss + node) == "okay", f"{mdss}{node} must be enabled")
        panel = mdss + "/dsi@ae94000/panel@0"
        compatible = read_string(board, panel, "compatible")
        require(compatible.split() == ["lenovo,tb371fc-tianma-nt36532", "novatek,nt36523"],
                "Expected the Tianma NT36532 panel")
        for link, (host, phy) in enumerate((("ae94000", "ae94400"), ("ae96000", "ae96400"))):
            dsi = f"{mdss}/dsi@{host}"
            host_out = f"{dsi}/ports/port@1/endpoint"
            panel_in = f"{panel}/ports/port@{link}/endpoint"
            properties = subprocess.check_output(["fdtget", "-p", board, dsi], text=True).split()
            require({"qcom,dual-dsi-mode", "qcom,sync-dual-dsi"}.issubset(properties) and
                    ("qcom,master-dsi" in properties) == (link == 0),
                    f"Expected synchronized DSI link {link} with DSI0 as master")
            require(read_cells(board, dsi, "phys") == read_cells(board, f"{mdss}/phy@{phy}", "phandle") and
                    read_cells(board, host_out, "data-lanes") == [0, 1, 2, 3] and
                    read_cells(board, host_out, "remote-endpoint") == read_cells(board, panel_in, "phandle") and
                    read_cells(board, panel_in, "remote-endpoint") == read_cells(board, host_out, "phandle"),
                    f"Unexpected PHY or panel routing on DSI link {link}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("board", type=Path)
    parser.add_argument("audit", type=Path)
    parser.add_argument("--display", choices=("none", "tianma"), default="none")
    parser.add_argument("--adreno", action="store_true")
    parser.add_argument("--wlan", action="store_true")
    parser.add_argument("--touch", action="store_true")
    args = parser.parse_args()
    verify(args.image, args.board, json.loads(args.audit.read_text()), args.display, args.adreno, args.wlan, args.touch)
    print(f"Verified ARM64 Image, RAM, TLMM, SPMI, UFS and USB2. "
          f"Display: {args.display}. Adreno: {args.adreno}. WLAN: {args.wlan}. Touch: {args.touch}.")


if __name__ == "__main__":
    main()
