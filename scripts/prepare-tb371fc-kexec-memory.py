#!/usr/bin/env python3
"""Fill the TB371FC diagnostic DTB with measured, usable physical RAM."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile


IOMEM_LINE = re.compile(r"( *)([0-9a-f]+)-([0-9a-f]+) : (.+)")
TARGET_MEMORY = "/memory@80000000"
V37_DTB_SHA256 = "01c29f5e78ecc4fa40941ae2853d22be03996b3facea0305ab8a94805e994fb8"
V37_RAM = (0xA4000000, 0xAE200000)


def decode_ranges(cells):
    if not cells or len(cells) % 4:
        raise ValueError("Expected 64-bit address and size pairs")
    for pos in range(0, len(cells), 4):
        ah, al, sh, sl = (int(cell, 16) for cell in cells[pos:pos + 4])
        start = (ah << 32) | al
        yield start, start + ((sh << 32) | sl)


def usable_ranges(text, banks):
    ram = []
    reserved = []
    inside_ram = False
    for line in text.splitlines():
        match = IOMEM_LINE.fullmatch(line)
        if not match:
            continue
        indent, first, last, label = match.groups()
        start, end = int(first, 16), int(last, 16) + 1
        if not indent:
            inside_ram = label == "System RAM"
            if inside_ram:
                if start >= end or not any(lo <= start < end <= hi for lo, hi in banks):
                    raise ValueError(f"System RAM is outside the runtime device tree: {line}")
                ram.append((start, end))
        elif inside_ram and label == "reserved":
            reserved.append((start, end))
    if not ram or not reserved:
        raise ValueError("Expected a root-visible iomem dump with RAM and reservations")
    return subtract_ranges(ram, reserved)


def subtract_ranges(ram, reserved):
    for first, last in reserved:
        next_ram = []
        for start, end in ram:
            if first >= end or last <= start:
                next_ram.append((start, end))
            else:
                if start < first:
                    next_ram.append((start, first))
                if last < end:
                    next_ram.append((last, end))
        ram = next_ram
    if not ram or any(start % 4096 or end % 4096 for start, end in ram):
        raise ValueError("Resulting RAM must be nonempty and 4 KiB aligned")
    return ram


def fdt_reserved_ranges(dtb, fdtget):
    blob = dtb.read_bytes()
    magic, size, _, _, reserve_offset = struct.unpack_from(">5I", blob)
    if magic != 0xd00dfeed or not 40 <= reserve_offset < size <= len(blob):
        raise ValueError("Malformed FDT reservation header")
    reserved = []
    for offset in range(reserve_offset, size - 15, 16):
        start, length = struct.unpack_from(">QQ", blob, offset)
        if not start and not length:
            break
        if length:
            reserved.append((start, start + length))
    else:
        raise ValueError("Unterminated FDT reservation map")

    def fdt(*args):
        return subprocess.check_output([fdtget, *args], text=True).split()

    root = "/reserved-memory"
    listing = subprocess.run([fdtget, "-l", dtb, root], capture_output=True, text=True, check=False)
    if listing.returncode == 0:
        if [fdt("-tx", dtb, root, name) for name in ("#address-cells", "#size-cells")] != [["2"], ["2"]]:
            raise ValueError("Unsupported reserved-memory address format")
        for child in listing.stdout.split():
            node = root + "/" + child
            properties = fdt("-p", dtb, node)
            if "reg" in properties:
                if "status" in properties and fdt("-ts", dtb, node, "status") == ["disabled"]:
                    continue
                reserved.extend(decode_ranges(fdt("-tx", dtb, node, "reg")))
    return reserved


def prepare(args):
    def get(path, node, prop, kind="x"):
        return subprocess.check_output(
            [args.fdtget, "-t", kind, path, node, prop], text=True).split()

    for dtb in (args.diagnostic, args.runtime):
        for prop in ("#address-cells", "#size-cells"):
            if get(dtb, "/", prop) != ["2"]:
                raise ValueError(f"Unsupported root {prop} in {dtb}")
    roots = subprocess.check_output([args.fdtget, "-l", args.diagnostic, "/"], text=True)
    if [node for node in roots.splitlines() if node == "memory" or node.startswith("memory@")] != [
        TARGET_MEMORY[1:]
    ]:
        raise ValueError("Expected one TB371FC diagnostic memory node")
    if get(args.diagnostic, TARGET_MEMORY, "reg") != ["0", "80000000", "0", "0"]:
        raise ValueError("Expected the original empty diagnostic memory node")
    runtime_node = TARGET_MEMORY if args.v37_audit else "/memory"
    for tree, node in ((args.diagnostic, TARGET_MEMORY), (args.runtime, runtime_node)):
        if get(tree, node, "device_type", "s") != ["memory"]:
            raise ValueError(f"Unexpected memory node in {tree}")

    lo, hi = args.load_start, args.load_end
    runtime_sha = hashlib.sha256(args.runtime.read_bytes()).hexdigest()
    if args.v37_audit:
        if runtime_sha != V37_DTB_SHA256 or (lo, hi) != V37_RAM:
            raise ValueError("The single-bank seed must use the exact verified v37 DTB and load window")
        audit = json.loads(args.v37_audit.read_text())
        if (audit.get("dtb_sha256") != runtime_sha or
            audit.get("ranges_end_exclusive") != [[hex(lo), hex(hi)]] or
            audit.get("usable_bytes") != hi - lo):
            raise ValueError("The v37 audit does not match the pinned memory window")
        ram = list(decode_ranges(get(args.runtime, runtime_node, "reg")))
        if ram != [V37_RAM]:
            raise ValueError("The archived v37 DTB does not contain the pinned 162 MiB bank")
    else:
        banks = []
        for start, end in sorted(decode_ranges(get(args.runtime, runtime_node, "reg"))):
            if start >= end or (banks and start < banks[-1][1]):
                raise ValueError("Runtime device tree contains an empty or overlapping memory bank")
            if banks and start == banks[-1][1]:
                banks[-1] = (banks[-1][0], end)
            else:
                banks.append((start, end))
        ram = usable_ranges(args.iomem.read_text(), banks)
    if args.dtsi_output:
        runtime_reserved = fdt_reserved_ranges(args.runtime, args.fdtget)
        board_reserved = fdt_reserved_ranges(args.diagnostic, args.fdtget)
        ram = subtract_ranges(ram, [(start & ~4095, (end + 4095) & ~4095)
                                    for start, end in runtime_reserved + board_reserved])
        if (args.require_splash or args.unattended) and not args.v37_audit and not any(
            start <= 0x9c000000 and 0x9c800000 <= end for start, end in runtime_reserved
        ):
            raise ValueError("The runtime FDT does not reserve the complete splash marker extent")
    if lo % 0x200000 or hi % 4096 or not any(first <= lo < hi <= last for first, last in ram):
        raise ValueError("Load window must start on a 2 MiB boundary and fit in one usable range")
    if args.single_bank:
        # Follow the same-model R87 isolation method with this device's window.
        ram = [(lo, hi)]
    if args.dtsi_output and not args.single_bank and sum(end - start for start, end in ram) < 6 * (1 << 30):
        raise ValueError("The source profile requires the complete measured TB371FC RAM map")
    cells = []
    for start, end in ram:
        size = end - start
        cells.extend(f"{part:x}" for part in (start >> 32, start & 0xffffffff, size >> 32, size & 0xffffffff))

    with tempfile.TemporaryDirectory() as temp:
        result = Path(temp) / "board.dtb"
        shutil.copyfile(args.diagnostic, result)
        subprocess.run([args.fdtput, "-t", "x", result, TARGET_MEMORY, "reg", *cells], check=True)
        if list(decode_ranges(get(result, TARGET_MEMORY, "reg"))) != ram:
            raise ValueError("The new device tree did not retain the verified RAM map")
        binary = result.read_bytes()
        with args.output.open("xb") as fp:
            fp.write(binary)
    if args.dtsi_output:
        banks = [f"<{' '.join(f'0x{value}' for value in cells[i:i + 4])}>"
                 for i in range(0, len(cells), 4)]
        with args.dtsi_output.open("x", encoding="ascii", newline="\n") as out:
            origin = "the pinned v37 archive" if args.v37_audit else "the TB371FC runtime FDT and iomem"
            out.write(f"// Generated from {origin}.\n")
            if args.v37_audit and (args.unattended or args.require_splash):
                # v37's observed splash is outside the 162 MiB bank.
                out.write("/ {\n\treserved-memory {\n\t\t#address-cells = <2>;\n"
                          "\t\t#size-cells = <2>;\n\t\tranges;\n"
                          "\t\ttb371fc-splash@9c000000 {\n"
                          "\t\t\treg = <0 0x9c000000 0 0x800000>;\n"
                          "\t\t\tno-map;\n\t\t};\n\t};\n};\n")
            out.write("&{/memory@80000000} {\n\treg = " + ",\n\t      ".join(banks) + ";\n};\n")
            if args.legacy_tlmm:
                out.write("\n&tlmm {\n\tgpio-reserved-ranges = <0 180>;\n"
                          "\t/delete-property/ wakeup-parent;\n};\n")
            if args.unattended:
                out.write("\n/ {\n\tchosen {\n\t\t#address-cells = <2>;\n"
                          "\t\t#size-cells = <2>;\n\t\tranges;\n"
                          "\t\tframebuffer@9c000000 {\n"
                          "\t\t\tcompatible = \"simple-framebuffer\";\n"
                          "\t\t\treg = <0 0x9c000000 0 0x78c000>;\n"
                          "\t\t\twidth = <2944>;\n\t\t\theight = <672>;\n"
                          "\t\t\tstride = <11776>;\n"
                          "\t\t\tformat = \"a8r8g8b8\";\n\t\t};\n\t};\n};\n")
            if args.pon_bootloader:
                out.write("\n&spmi_bus {\n\tpm8150_0: pmic@0 {\n"
                          "\t\tcompatible = \"qcom,pm8150\", \"qcom,spmi-pmic\";\n"
                          "\t\treg = <0x0 0x0>;\n"
                          "\t\t#address-cells = <1>;\n"
                          "\t\t#size-cells = <0>;\n\n"
                          "\t\tpon: pon@800 {\n"
                          "\t\t\tcompatible = \"qcom,pm8998-pon\";\n"
                          "\t\t\treg = <0x0800>;\n"
                          "\t\t\tmode-normal = <0>;\n"
                          "\t\t\tmode-recovery = <1>;\n"
                          "\t\t\tmode-bootloader = <2>;\n"
                          "\t\t};\n\t};\n};\n")
    print(json.dumps({
        "dtb_sha256": hashlib.sha256(binary).hexdigest(),
        "ranges_end_exclusive": [[hex(start), hex(end)] for start, end in ram],
        "usable_bytes": sum(end - start for start, end in ram),
        "tlmm_profile": "legacy" if args.legacy_tlmm else "narrow",
        "unattended": args.unattended,
        "pon_bootloader": args.pon_bootloader,
        "memory_source": "v37_archive" if args.v37_audit else "runtime_fdt_and_iomem",
        "runtime_dtb_sha256": runtime_sha,
        "iomem_sha256": hashlib.sha256(args.iomem.read_bytes()).hexdigest() if args.iomem else None,
        "kexec_mem_min": hex(lo),
        "kexec_mem_max_inclusive": hex(hi - 1),
    }, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("diagnostic", "runtime", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--iomem", type=Path)
    source.add_argument("--v37-audit", type=Path, help="Use the pinned archived 162 MiB memory seed")
    parser.add_argument("--fdtget", default="fdtget")
    parser.add_argument("--fdtput", default="fdtput")
    parser.add_argument("--dtsi-output", type=Path,
                        help="Write the complete audited map as a source include")
    parser.add_argument("--require-splash", action="store_true",
                        help="Verify the optional early splash marker is covered by the runtime FDT")
    parser.add_argument("--legacy-tlmm", action="store_true")
    parser.add_argument("--unattended", action="store_true")
    parser.add_argument("--pon-bootloader", action="store_true")
    parser.add_argument("--single-bank", action="store_true",
                        help="Expose only the verified kexec window to the new kernel")
    for name in ("start", "end"):
        parser.add_argument("--load-" + name, type=lambda value: int(value, 0), required=True)
    args = parser.parse_args()
    if (args.require_splash or args.unattended or args.legacy_tlmm or args.pon_bootloader) and not args.dtsi_output:
        parser.error("Source DT options require --dtsi-output")
    if args.v37_audit and (not args.single_bank or not args.dtsi_output):
        parser.error("--v37-audit requires --single-bank and --dtsi-output")
    if args.pon_bootloader and not args.unattended:
        parser.error("--pon-bootloader requires --unattended")
    prepare(args)
