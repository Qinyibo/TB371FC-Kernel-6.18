#!/usr/bin/env python3
"""Add the TB371FC's qualified QCA6390 nodes to the test-156 second-stage DTB."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess


BASE_SHA256 = "23fe4d8106cf28c2a5a2db8779a005ab5dfb4df1a743b53bae46254b97e6610c"
WLAN_SHA256 = "4b875c1949e62f0af2848f2bf5d65f1c06c8984f8f5b56b9a920d6ddb2b1295a"
RPMH = "/soc@0/rsc@18200000"
PCIE = "/soc@0/pcie@1c00000"
TLMM = "/soc@0/pinctrl@f100000"
PATHS = {
    "pcie0": PCIE,
    "pcie0_phy": "/soc@0/phy@1c06000",
    "pcieport0": PCIE + "/pcie@0",
    "tlmm": TLMM,
    "vreg_s4a": RPMH + "/regulators-0/smps4",
    "vreg_s5a": RPMH + "/regulators-0/smps5",
    "vreg_s6a": RPMH + "/regulators-0/smps6",
    "vreg_l5a": RPMH + "/regulators-0/ldo5",
    "vreg_l9a": RPMH + "/regulators-0/ldo9",
    "vreg_s8c": RPMH + "/regulators-1/smps8",
}


def check_sha(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"{path}: expected SHA-256 {expected}, got {actual}")


def dtc(source, target, input_format, output_format):
    subprocess.run(
        ["dtc", "-q", "-I", input_format, "-O", output_format, "-o", target, source],
        check=True,
    )


def prop(dtb, path, name, kind="s"):
    return subprocess.check_output(["fdtget", "-t", kind, dtb, path, name], text=True).strip()


def require(actual, expected, name):
    if actual != expected:
        raise SystemExit(f"{name}: expected {expected}, got {actual}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="Unmodified second stage board.dtb from test-156")
    parser.add_argument("wlan", type=Path, help="QCA6390 dtsi produced by prototype patch 0003")
    parser.add_argument("out", type=Path, help="New directory for generated source and DTB")
    args = parser.parse_args()
    check_sha(args.base, BASE_SHA256)
    check_sha(args.wlan, WLAN_SHA256)
    args.out.mkdir()

    base_source = args.out / "baseline.dts"
    roundtrip = args.out / "baseline-roundtrip.dtb"
    dtc(args.base, base_source, "dtb", "dts")
    dtc(base_source, roundtrip, "dts", "dtb")
    check_sha(roundtrip, BASE_SHA256)
    for name, path in PATHS.items():
        if name.startswith("vreg_"):
            require(prop(args.base, path, "regulator-name"), name, path)

    wlan = args.wlan.read_text(encoding="utf-8").replace("GPIO_ACTIVE_HIGH", "0")
    wlan = re.sub(r"&([a-zA-Z0-9_]+)",
                  lambda match: f"&{{{PATHS[match[1]]}}}" if match[1] in PATHS else match[0],
                  wlan)
    candidate_source = args.out / "board.dts"
    candidate_source.write_text(base_source.read_text(encoding="utf-8") + "\n" + wlan,
                                encoding="utf-8")
    candidate = args.out / "board.dtb"
    dtc(candidate_source, candidate, "dts", "dtb")

    for path in [PCIE, PATHS["pcie0_phy"]]:
        require(prop(candidate, path, "status"), "okay", path)
    for path in ["/soc@0/pcie@1c08000", "/soc@0/pcie@1c10000"]:
        require(prop(candidate, path, "status"), prop(args.base, path, "status"), path)
    require(prop(candidate, "/qca6390-pmu", "compatible"), "qcom,qca6390-pmu", "QCA6390 PMU")
    require(prop(candidate, PATHS["pcieport0"] + "/wifi@0", "compatible"),
            "pci17cb,1101", "QCA6390 endpoint")
    require(prop(candidate, TLMM, "gpio-reserved-ranges", "x"), "1c 4", "TLMM reserved GPIO")
    require(prop(candidate, TLMM, "wakeup-parent", "x"),
            prop(args.base, TLMM, "wakeup-parent", "x"), "TLMM wakeup-parent")
    print(f"{hashlib.sha256(candidate.read_bytes()).hexdigest()}  {candidate}")


if __name__ == "__main__":
    main()
