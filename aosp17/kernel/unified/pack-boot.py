#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Regenerate boot v2 from the locked Venus01 envelope and verified module set."""
import gzip
import hashlib
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys

BASE = "a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240"
BASE_DTB = "de030436163b669fc1e4854980c1396d99d38e589114ac63759752caac4bedd4"
DTB = "6389426e82b2eab4ff4f11fecdd72c079e6f7d3b8b0744906053443bba324056"


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def patch_board_dtb(src, dst):
    """Apply the board's camera, Venus and Prime CPU nodes to the pinned DTB."""
    if digest(src) != BASE_DTB:
        raise ValueError("base board DTB mismatch")
    dst.write_bytes(src.read_bytes())

    def cmd(*argv):
        return subprocess.check_output(argv, text=True).strip()

    rd = lambda n, k, t="s": cmd("fdtget", "-t", t, str(dst), n, k)
    sub = lambda n: cmd("fdtget", "-l", str(dst), n).splitlines()
    put = lambda n, k, t, *v: cmd("fdtput", "-t", t, str(dst), n, k, *map(str, v))
    create = lambda n: cmd("fdtput", "-c", str(dst), n)
    hx = lambda n, k: int(rd(n, k, "x"), 16)

    soc = "/soc@0"
    pin = soc + "/pinctrl@f100000"
    cc = soc + "/clock-controller@ad00000"
    c0 = soc + "/cci@ac4f000"
    c1 = soc + "/cci@ac50000"
    cam = soc + "/camss@ac6a000"
    pc = soc + "/rsc@18200000/regulators-1"

    if "lenovo,tb371fc" not in rd("/", "compatible").split():
        raise ValueError("unexpected board compatible")
    if rd(c0, "status") != "okay" or rd(cc, "status") != "okay" or rd(cam, "status") != "okay":
        raise ValueError("rear camera prerequisites not okay")
    if rd(c1, "status") != "disabled" or rd(c0 + "/i2c-bus@0/camera@10", "compatible") != "samsung,s5k4h7":
        raise ValueError("unexpected CCI baseline")
    if rd(pc, "qcom,pmic-id") != "c" or rd(pc, "compatible") != "qcom,pm8150l-rpmh-regulators":
        raise ValueError("PMIC C regulators node mismatch")
    if (hx(pc, "vdd-l2-l3-supply") != hx(pc + "/smps8", "phandle")
            or hx(pc, "vdd-l4-l5-l6-supply") != hx(pc + "/bob", "phandle")
            or hx(pc, "vdd-l7-l11-supply") != hx(pc + "/bob", "phandle")):
        raise ValueError("PMIC C parent supply mismatch")
    if {"ldo2", "ldo4", "ldo7"}.intersection(sub(pc)):
        raise ValueError("PMIC C camera LDOs already exist")
    if hx(pc + "/ldo5", "regulator-min-microvolt") != 1800000 or hx(pc + "/ldo5", "regulator-max-microvolt") != 1800000:
        raise ValueError("cam_vio ldo5 mismatch")
    reserved = [int(w, 16) for w in rd(pin, "gpio-reserved-ranges", "x").split()]
    if any(n <= g < n + w for n, w in zip(reserved[::2], reserved[1::2]) for g in (92, 95)):
        raise ValueError("front camera GPIO reserved")
    if sub(c1 + "/i2c-bus@0") or sub(cam + "/ports/port@1"):
        raise ValueError("front camera nodes already populated")

    old_dts = cmd("dtc", "-q", "-I", "dtb", "-O", "dts", str(dst))
    nxt = max(int(v, 16) for v in re.findall(r"\bphandle = <(0x[0-9a-f]+)>;", old_dts)) + 1

    def alloc_phandle(node):
        nonlocal nxt
        val = f"{nxt:x}"
        nxt += 1
        put(node, "phandle", "x", val)
        return val

    def add_rail(name, label, uv):
        node = pc + "/" + name
        create(node)
        put(node, "regulator-name", "s", label)
        put(node, "regulator-min-microvolt", "u", uv)
        put(node, "regulator-max-microvolt", "u", uv)
        return alloc_phandle(node)

    io_ph = format(hx(pc + "/ldo5", "phandle"), "x")
    front_av_ph = add_rail("ldo4", "tb371fc_front_ana", 2800000)
    front_dv_ph = add_rail("ldo2", "tb371fc_front_dig", 1104000)
    rear_af_ph = add_rail("ldo7", "tb371fc_rear_vaf", 2800000)

    af_node = c0 + "/i2c-bus@0/focus@c"
    create(af_node)
    put(af_node, "compatible", "s", "lenovo,tb371fc-gt9772")
    put(af_node, "reg", "u", 0x0C)
    put(af_node, "vaf-supply", "x", rear_af_ph)

    state = pin + "/tb371fc-front-id-state"
    create(state)
    state_ph = alloc_phandle(state)
    for name, gpio, func, ma, bias in (
        ("reset-pins", "gpio92", "gpio", 2, "bias-pull-down"),
        ("mclk-pins", "gpio95", "cam_mclk", 16, "bias-disable"),
    ):
        n = state + "/" + name
        create(n)
        put(n, "pins", "s", gpio)
        put(n, "function", "s", func)
        put(n, "drive-strength", "u", ma)
        cmd("fdtput", str(dst), n, bias)

    front = c1 + "/i2c-bus@0/camera@20"
    create(front)
    put(front, "compatible", "s", "lenovo,tb371fc-hi1339-raw")
    put(front, "reg", "u", 0x20)
    cc_ph = format(hx(cc, "phandle"), "x")
    pin_ph = format(hx(pin, "phandle"), "x")
    put(front, "clocks", "x", cc_ph, "4b")
    put(front, "assigned-clocks", "x", cc_ph, "4b")
    put(front, "assigned-clock-rates", "u", 24000000)
    put(front, "reset-gpios", "x", pin_ph, "5c", "1")
    put(front, "pinctrl-names", "s", "default")
    put(front, "pinctrl-0", "x", state_ph)
    put(front, "vddio-supply", "x", io_ph)
    put(front, "vdda-supply", "x", front_av_ph)
    put(front, "vddd-supply", "x", front_dv_ph)
    put(c1 + "/i2c-bus@1", "status", "s", "disabled")
    put(c1, "status", "s", "okay")

    create(front + "/port")
    tx_ep = front + "/port/endpoint"
    rx_ep = cam + "/ports/port@1/endpoint"
    create(tx_ep)
    create(rx_ep)
    tx_ph = alloc_phandle(tx_ep)
    rx_ph = alloc_phandle(rx_ep)
    put(tx_ep, "remote-endpoint", "x", rx_ph)
    put(rx_ep, "remote-endpoint", "x", tx_ph)
    put(tx_ep, "clock-lanes", "u", 0)
    put(tx_ep, "data-lanes", "u", 1, 2, 3, 4)
    put(tx_ep, "link-frequencies", "x", "0", f"{624000000:x}")
    put(rx_ep, "clock-lanes", "u", 7)
    put(rx_ep, "data-lanes", "u", 0, 1, 2, 3)
    put(rx_ep, "bus-type", "u", 4)

    # SM8250 video_cc_mvs0c_clk (/2 divider) rounds 444 MHz up to 507 MHz
    # (1014 MHz / 2). Add opp-507000000 with the same turbo corner so
    # dev_pm_opp_set_rate(444 MHz) succeeds and load_scale_bw() runs on 4K.
    v_opp = "/soc@0/video-codec@aa00000/opp-table"
    v_req = cmd("fdtget", "-t", "x", str(dst), v_opp + "/opp-444000000", "required-opps").split()
    v_507 = v_opp + "/opp-507000000"
    create(v_507)
    put(v_507, "opp-hz", "x", "0", f"{507000000:x}")
    put(v_507, "required-opps", "x", *v_req)

    # The SM8250-AC LUT has a 3.1872 GHz row missing from sm8250.dtsi.
    # Keep the top OPP's peak bandwidth. EPSS supplies the voltage and
    # qcom-cpufreq-hw enables only frequencies present in the hardware LUT.
    prime = "/opp-table-cpu7"
    peak = rd(prime + "/opp-3091200000", "opp-peak-kBps", "u").split()
    top = prime + "/opp-3187200000"
    create(top)
    put(top, "opp-hz", "x", "0", f"{3187200000:x}")
    put(top, "opp-peak-kBps", "u", *peak)

    if digest(dst) != DTB:
        raise ValueError(("patched board DTB digest mismatch", digest(dst)))


def rebuild(data, modules):
    # Preserve newc headers (including device nodes), filenames and record order.
    files = {"lib/modules/" + p.name: p for p in modules.iterdir()}
    # PAS and both split firmware sets must share one post-switch_root owner.
    board = Path(__file__).resolve().parents[2] / "device/lenovo/tb371fc"
    moved = {"lib/" + line.split("|")[0].removeprefix("vendor/")
             for line in (board / "proprietary-files.txt").read_text().splitlines()
             if line.startswith(("vendor/firmware/qcom/sm8250/adsp.",
                                 "vendor/firmware/qcom/sm8250/slpi."))}
    if len(moved) != 42:
        raise ValueError("ADSP/SLPI split firmware inventory")
    moved.add("lib/modules/qcom_q6v5_pas.ko")
    # FirstStageMain copies /system/etc/ramdisk/build.prop before mounting system.
    ramdisk = Path(__file__).resolve().with_name("ramdisk")
    expected = {"etc", "etc/ramdisk", "etc/ramdisk/build.prop"}
    entries = {str(p.relative_to(ramdisk)) for p in ramdisk.rglob("*")}
    if entries != expected or any((ramdisk / p).is_symlink() for p in entries):
        raise ValueError(("ramdisk input inventory", entries))
    out = bytearray()
    pos = 0
    while True:
        header = data[pos:pos+110]
        if header[:6] != b"070701":
            raise ValueError(("expected uncompressed newc entry", pos))
        mode, links, size, length = [int(header[i:i+8], 16) for i in (14, 38, 54, 94)]
        start = (pos + 110 + length + 3) & ~3
        name = data[pos+110:pos+109+length].decode()
        content = data[start:start+size]
        if name in moved:
            if not stat.S_ISREG(mode) or links != 1:
                raise ValueError(name)
            moved.remove(name)
            pos = (start + size + 3) & ~3
            continue
        if name.startswith("system/"):
            raise ValueError(("unexpected system tree in boot template", name))
        if name == "TRAILER!!!":
            if moved:
                raise ValueError(("missing PAS inputs", moved))
            if any(data[start:]):
                raise ValueError("trailing archive after TRAILER")
            next_ino = 0x00F00001
            for extra_name in sorted(files):
                if not extra_name.startswith("lib/modules/"):
                    raise ValueError(("unexpected extra file", extra_name))
                extra_bytes = files.pop(extra_name).read_bytes()
                name_bytes = extra_name.encode() + b"\0"
                extra_hdr = (
                    f"070701{next_ino:08X}000081A4000000000000000000000001"
                    f"00000000{len(extra_bytes):08X}0000000000000000"
                    f"0000000000000000{len(name_bytes):08X}00000000"
                ).encode()
                next_ino += 1
                out.extend(extra_hdr)
                out.extend(name_bytes)
                out.extend(bytes(-(110 + len(name_bytes)) % 4))
                out.extend(extra_bytes)
                out.extend(bytes(-len(extra_bytes) % 4))
            # mkbootfs emits the only trailer. The template already owns system/.
            out.extend(subprocess.check_output(["mkbootfs", f"{ramdisk}=system"]))
            out.extend(bytes(-len(out) % 512))
            return out
        if name.startswith("lib/modules/"):
            if not stat.S_ISREG(mode) or links != 1:
                raise ValueError(name)
            content = files.pop(name).read_bytes()
            header = header[:54] + f"{len(content):08X}".encode() + header[62:]
        out.extend(header)
        out.extend(data[pos+110:start])
        out.extend(content)
        out.extend(bytes(-len(out) % 4))
        pos = (start + size + 3) & ~3


def unpack(image, dest, expected_dtb):
    args = subprocess.check_output(["unpack_bootimg", "--boot_img", image, "--out",
                                    dest, "--format=mkbootimg"], text=True)
    args = shlex.split(args)
    for key in ("--kernel", "--ramdisk", "--dtb"):
        index = args.index(key)+1
        if args[index] != str(Path(dest, key[2:])):
            raise ValueError((key, args[index]))
        args[index] = key[2:]
    if args[args.index("--header_version")+1] != "2" or digest(Path(dest, "dtb")) != expected_dtb:
        raise ValueError("boot header or board DTB mismatch")
    return args


def main(base, kernel, modules):
    if digest(base) != BASE:
        raise ValueError("expected Venus01 boot")
    args = unpack(base, "before", BASE_DTB)
    with gzip.open("before/ramdisk", "rb") as stream:
        raw = rebuild(stream.read(), modules)
    with open("ramdisk", "xb") as output:
        subprocess.run(["gzip", "-n", "-9"], input=raw, stdout=output, check=True)
    patch_board_dtb(Path("before/dtb"), Path("board.dtb"))
    args[args.index("--kernel")+1] = str(kernel)
    args[args.index("--dtb")+1] = "board.dtb"
    image = Path("boot.img")
    subprocess.run(["mkbootimg", *args, "--output", image], check=True)
    if image.stat().st_size > 96*1024*1024:
        raise ValueError("boot size")
    checked = unpack(image, "after", DTB)
    args[args.index("--kernel")+1] = "kernel"
    args[args.index("--dtb")+1] = "dtb"
    if checked != args or digest(Path("after/kernel")) != digest(kernel):
        raise ValueError("boot envelope/kernel round trip failed")
    with gzip.open("after/ramdisk", "rb") as stream:
        if stream.read() != raw:
            raise ValueError("ramdisk payload mismatch")
    print("boot v2", image.stat().st_size, digest(image), "dtb", DTB)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
