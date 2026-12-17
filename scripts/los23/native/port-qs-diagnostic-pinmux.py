#!/usr/bin/env python3
"""Port only the known QS pinmux to an ACK TB371FC diagnostic DTB.

Never enable codec nodes, change reset or TDM data direction, or modify a
boot image. The input must have the audio AFE topology; fail closed on a
different pinctrl configuration instead of overriding it.
"""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile

SOC = "/soc@0"
PINS = SOC + "/pinctrl@f100000"
STATE = PINS + "/pri-mi2s-active-state"
AFE = SOC + "/remoteproc@17300000/glink-edge/apr/service@4/dais"
GROUPS = {
    "sclk-pins": (138, "sck", True),
    "ws-pins": (141, "ws", True),
    "data0-pins": (139, "data0", False),
    "data1-pins": (140, "data1", False),
}


def run(*args):
    return subprocess.check_output(args, text=True).strip()


def fix(dtb):
    def get(node, key, kind="s"):
        return run("fdtget", "-t", kind, str(dtb), node, key)

    def props(node):
        return set(run("fdtget", "-p", str(dtb), node).splitlines())

    def put(node, key, kind="s", *values):
        run("fdtput", "-t", kind, str(dtb), node, key, *values)

    def require(condition, message):
        if not condition:
            raise ValueError(message)

    require("lenovo,tb371fc" in get("/", "compatible").split(),
            "not a TB371FC DTB")
    require("qcom,q6afe-dais" in get(AFE, "compatible").split(),
            "missing TB371FC AFE platform consumer")
    require(int(get(AFE + "/dai@18", "reg", "x"), 16) == 0x18,
            "missing primary TDM endpoint")

    handles = props(STATE)
    current = next((int(get(STATE, prop, "x"), 16)
                    for prop in ("phandle", "linux,phandle") if prop in handles), None)
    if "phandle" in handles and "linux,phandle" in handles:
        require(current == int(get(STATE, "linux,phandle", "x"), 16),
                "conflicting state phandles")
    afe_props = props(AFE)
    if "pinctrl-names" in afe_props or "pinctrl-0" in afe_props:
        require("pinctrl-names" in afe_props and "pinctrl-0" in afe_props
                and get(AFE, "pinctrl-names") == "default"
                and current is not None and get(AFE, "pinctrl-0", "x").split() == [f"{current:x}"],
                "AFE already has another pinctrl topology; resolve manually")

    for name, (pin, function, _) in GROUPS.items():
        node = f"{STATE}/{name}"
        require(get(node, "pins") == f"gpio{pin}" and get(node, "function") == f"mi2s0_{function}",
                f"unexpected pin mux at {node}")
        require("output-low" not in props(node) and "input-enable" not in props(node),
                f"unexpected direction at {node}")

    if current is None:
        dts = run("dtc", "-q", "-I", "dtb", "-O", "dts", str(dtb))
        values = [int(x, 16) for x in re.findall(
            r"^\s*(?:linux,)?phandle\s*=\s*<(0x[0-9a-f]+)>;", dts, re.M)]
        current = max(values, default=0) + 1
        require(0 < current < 0xffffffff, "no usable phandle")
    put(STATE, "phandle", "x", f"{current:x}")

    for name, (_, _, output_high) in GROUPS.items():
        node = f"{STATE}/{name}"
        if "bias-pull-down" in props(node) or "bias-pull-up" in props(node):
            raise ValueError(f"unexpected pull setting at {node}")
        put(node, "drive-strength", "u", "8")
        put(node, "bias-disable")
        if output_high:
            put(node, "output-high")
        elif "output-high" in props(node):
            run("fdtput", "-d", str(dtb), node, "output-high")
    put(AFE, "pinctrl-names", "s", "default")
    put(AFE, "pinctrl-0", "x", f"{current:x}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--input-sha256", required=True)
    args = parser.parse_args()
    data = args.input.read_bytes()
    if hashlib.sha256(data).hexdigest() != args.input_sha256.lower():
        parser.error("input DTB SHA-256 mismatch")
    if args.output.exists() or args.input.resolve() == args.output.resolve():
        parser.error("output must be a new file")
    with tempfile.TemporaryDirectory() as tmp:
        candidate = Path(tmp) / "candidate.dtb"
        candidate.write_bytes(data)
        fix(candidate)
        result = candidate.read_bytes()
    with args.output.open("xb") as f:
        f.write(result)
    print(hashlib.sha256(result).hexdigest(), args.output)


if __name__ == "__main__":
    main()
