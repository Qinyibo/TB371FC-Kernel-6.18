#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Cross-check the 8 GiB TB371FC live FDT against /proc/iomem and /proc/meminfo."""
import argparse
from pathlib import Path
import re
import subprocess


def require(ok, why):
    if not ok:
        raise ValueError(why)


def merged(entries):
    result = []
    for start, end in sorted(entries):
        require(end > start and start % 4096 == end % 4096 == 0, (start, end))
        if result:
            require(start >= result[-1][1], "overlapping ranges")
            if start == result[-1][1]:
                result[-1] = (result[-1][0], end)
                continue
        result.append((start, end))
    return result


def kib(entries):
    return sum(end - start for start, end in entries) // 1024


def cross_check(ram, banks, iomem, zones, log, total, cma, initrd):
    """Reconcile the TB371FC 4 KiB kernel's boot reservations and managed pages."""
    counts = []
    for part in re.split(r"^Node +\d+, zone +", zones, flags=re.M)[1:]:
        name = part.splitlines()[0].strip()
        fields = re.findall(r"^ +(present|managed) +(\d+)$", part, re.M)
        require(len(fields) == 2 and {k for k, _ in fields} == {"present", "managed"}, name)
        row = {k: int(v) for k, v in fields}
        require(row["managed"] <= row["present"], name)
        counts.append(row)
    for key, value in (("present", kib(banks)), ("managed", total)):
        measured = 4 * sum(z[key] for z in counts)
        require(measured == value, (key, measured, value))

    def freed(label):
        values = re.findall(rf"Freeing {label} memory: (\d+)K\b", log)
        require(len(values) == 1, ("missing or duplicate boot log entry", label))
        return int(values[0])

    # Nested rows record the boot-time claim even after initrd and init are freed.
    entries = [(int(a, 16), int(b, 16) + 1) for a, b in re.findall(
        r"^  ([0-9a-f]+)-([0-9a-f]+) : (?:reserved|Kernel code|Kernel data)$", iomem, re.M)]
    reservations = merged((a, b) for a, b in entries
                          if any(start <= a < b <= end for start, end in ram))
    start, end = initrd
    require(start < end and any(a <= start and end <= b for a, b in reservations),
            "initrd outside nested reservations")
    released = freed("initrd")
    require(released == ((end & ~4095) - ((start + 4095) & ~4095)) // 1024,
            "initrd size disagrees with live FDT")
    init = freed("unused kernel")
    net = kib(reservations) - cma - released - init
    require(net == kib(ram) - total, ("unreconciled reservations (KiB)", net, kib(ram) - total))
    # mm_init.c prints free pages, not managed pages, in the first field.
    boot = re.findall(r"Memory: (\d+)K/(\d+)K available \([^\n]*? (\d+)K reserved, "
                      r"(\d+)K cma-reserved\)", log)
    require(len(boot) == 1, "expected one ACK boot memory report")
    free, physical, reserved, early_cma = map(int, boot[0])
    require(physical == kib(banks) and cma == early_cma, "boot layout differs from runtime")
    require(physical - reserved + released + init == total, "boot log disagrees with MemTotal")
    used = physical - reserved - early_cma - free
    require(used >= 0, "free pages exceed early managed pages")
    print(f"KiB nested={kib(reservations)} reusable-CMA={cma} freed-initrd={released} "
          f"freed-init={init} net={net} managed={total} early-in-use={used}")


def audit(fdt, iomem, meminfo, accounting=None):
    def read(flag, path, *prop):
        return subprocess.check_output(["fdtget", flag, fdt, path, *prop], text=True).split()

    def cells(path, prop):
        return [int(s, 16) for s in read("-tx", path, prop)]

    def regs(path):
        words = cells(path, "reg")
        require(words and len(words) % 4 == 0, path)
        for i in range(0, len(words), 4):
            a, b, c, d = words[i:i + 4]
            addr = (a << 32) + b
            yield addr, addr + (c << 32) + d

    for node in ("/", "/reserved-memory"):
        for name in ("#address-cells", "#size-cells"):
            require(cells(node, name) == [2], (node, name))
    tlmm = "/soc@0/pinctrl@f100000"
    pdc = "/soc@0/interrupt-controller@b220000"
    require(cells(tlmm, "gpio-reserved-ranges") == [28, 4], "GPIO reservation")
    wake = cells(tlmm, "wakeup-parent")
    require(len(wake) == 1 and wake == cells(pdc, "phandle")
            and "qcom,sm8250-pdc" in read("-ts", pdc, "compatible"), "PDC")
    banks = merged(regs("/memory@80000000"))
    excluded = []
    for name in read("-l", "/reserved-memory"):
        node = "/reserved-memory/" + name
        props = read("-p", node)
        if "no-map" in props:
            require("status" not in props or read("-ts", node, "status") == ["okay"], node)
            excluded.extend(regs(node))
    blocked = merged(excluded)
    ram = merged((int(a, 16), int(b, 16) + 1) for a, b in re.findall(
        r"^([0-9a-f]+)-([0-9a-f]+) : System RAM$", iomem, re.M))
    require(ram and merged(ram + blocked) == banks, "FDT does not partition into RAM and no-map")
    require((0x1d3000000, 0x1d8000000) in blocked, "missing high guard")
    require((0x9c000000, 0x9e300000) in excluded, "missing 35 MiB boot splash reservation")
    ramoops = "/reserved-memory/ramoops@9e400000"
    require("ramoops" in read("-ts", ramoops, "compatible") and
            list(regs(ramoops)) == [(0x9e400000, 0x9e500000)], "ramoops reservation changed")
    require(re.search(r"^  9e400000-9e4fffff : reserved$", iomem, re.M), "ramoops not reserved")
    require(banks == [(0x80000000, 0xbbb00000), (0xc0000000, 0x280000000)], banks)
    info = dict(re.findall(r"^(MemTotal|CmaTotal):\s+(\d+) kB$", meminfo, re.M))
    total = int(info["MemTotal"])
    cma = int(info["CmaTotal"])
    require(7 * 1024**2 < total <= kib(ram) and 0 < cma < total, info)
    print(f"TLMM=1c 4 PDC={wake[0]:#x} no-map regions={len(excluded)}")
    print(f"KiB outside-FDT={8*1024**2-kib(banks)} banks={kib(banks)} "
          f"no-map={kib(blocked)} System-RAM={kib(ram)}")
    print(f"KiB MemTotal={total} kernel-and-reserved={kib(ram)-total} CmaTotal={cma}")
    if accounting is not None:
        def chosen_address(prop):
            hi, lo = cells("/chosen", prop)
            return (hi << 32) | lo

        zones, log = accounting
        cross_check(ram, banks, iomem, zones.read_text(), log.read_text(), total, cma,
                    (chosen_address("linux,initrd-start"), chosen_address("linux,initrd-end")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("fdt", "iomem", "meminfo"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--accounting", nargs=2, type=Path, metavar=("ZONEINFO", "BOOT_LOG"),
                        help="also verify the 4 KiB page and boot memory accounting")
    args = parser.parse_args()
    audit(args.fdt, args.iomem.read_text(), args.meminfo.read_text(), args.accounting)
