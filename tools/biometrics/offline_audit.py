#!/usr/bin/env python3
"""Inventory TB371FC biometric dependencies. Does not touch a device or enable authentication."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

GOODIX = "goodix,fingerprint"
FACE = "android.hardware.biometrics.face"
FP = "android.hardware.biometrics.fingerprint"
LEGACY = ("vendor.qti.hardware.qseecom", "android.hardware.keymaster",
          "android.hardware.gatekeeper")
ELFS = (
    "bin/hw/android.hardware.biometrics.fingerprint@2.1-service",
    "lib64/hw/fingerprint.default.so", "lib64/libgoodixhwfingerprint.so",
    "lib64/libgf_hal.so", "lib64/libgf_ca.so", "lib64/libQSEEComAPI.so",
)
DT_PROPS = ("status", "interrupt-parent", "interrupts", "fp-gpio-irq",
            "fp-gpio-reset", "goodix_vdd-supply", "vdd-supply", "pinctrl-0")


def board(path):
    if path.suffix == ".dts":
        dts = path.read_text()
    else:
        dts = subprocess.run(["dtc", "-q", "-I", "dtb", "-O", "dts", str(path)],
                             check=True, capture_output=True, text=True).stdout
    nodes = []
    for match in re.finditer(r'(?m)^\s*([\w,.@-]+)\s*\{([^{}]*?)^\s*\};', dts, re.S | re.M):
        name, body = match.groups()
        if not re.search(r'(?m)^\s*compatible\s*=\s*"' + re.escape(GOODIX) + r'"\s*;', body):
            continue
        props = {k: v.strip() for k, v in re.findall(r'(?m)^\s*([\w,.-]+)\s*=\s*([^;\n]+);', body)}
        nodes.append({"name": name, "properties": {k: props[k] for k in DT_PROPS if k in props}})
    # An overlay uses fixups for external phandles. Do not turn placeholders into guessed rails.
    fixups = []
    for symbol, expression in re.findall(r"(?m)^\s*([\w,.-]+)\s*=\s*([^;\n]+);", dts):
        if "goodix_fp:" not in expression:
            continue
        split = re.escape(chr(92)) + "+0"
        refs = [ref for part in expression.split('"')
                for ref in re.split(split, part) if "/goodix_fp:" in ref]
        if refs:
            fixups.append({"symbol": symbol, "references": refs})
    return {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "nodes": nodes, "external_fixups": fixups}


def inventory(root):
    if not (root / "etc").is_dir():
        raise RuntimeError("Vendor tree has no etc directory")
    manifests = sorted((root / "etc/vintf").glob("manifest*.xml"))
    manifests += sorted((root / "etc/vintf/manifest").glob("*.xml"))
    relevant, xml_errors = [], []
    for path in manifests:
        try:
            tree = ET.parse(path)
        except ET.ParseError:
            xml_errors.append(str(path.relative_to(root)))
            continue
        for hal in tree.findall(".//hal"):
            name = hal.findtext("name", "")
            if "biometric" in name or name in LEGACY or "keymint" in name:
                relevant.append({"name": name, "format": hal.get("format"),
                                 "versions": [x.text for x in hal.findall("version")],
                                 "file": str(path.relative_to(root))})
    features = []
    for sub in ("etc/permissions", "etc/sysconfig"):
        for path in sorted((root / sub).glob("*.xml")):
            try:
                tree = ET.parse(path)
            except ET.ParseError:
                xml_errors.append(str(path.relative_to(root)))
                continue
            for tag in tree.getroot():
                if tag.tag in ("feature", "unavailable-feature") and tag.get("name") in (
                        "android.hardware.fingerprint", "android.hardware.biometrics.face"):
                    features.append({"name": tag.get("name"), "kind": tag.tag,
                                     "file": str(path.relative_to(root))})
    elfs = {}
    for name in ELFS:
        path = root / name
        if not path.is_file():
            elfs[name] = None
            continue
        elf = subprocess.run(["readelf", "-d", str(path)], check=True, text=True, capture_output=True)
        elfs[name] = {"needed": re.findall(r"Shared library: \[([^\]]+)\]", elf.stdout),
                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    init_names = [str(p.relative_to(root)) for p in sorted((root / "etc/init").rglob("*.rc"))
                  if re.search(r"fingerprint|faceauth|faceunlock|qseecom|keymint|gatekeeper|keymaster", p.name)]
    names = {entry["name"] for entry in relevant}
    return {"hal_declarations": relevant, "features": features, "elf_inventory": elfs,
            "related_init_files": init_names, "xml_parse_errors": xml_errors,
            "face_declared": FACE in names, "fingerprint_declared": FP in names,
            "legacy_security_declarations": sorted(names.intersection(LEGACY))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vendor-tree", type=Path, required=True)
    parser.add_argument("--board", type=Path, action="append", required=True)
    parser.add_argument("--kernel-config", type=Path, required=True)
    args = parser.parse_args()
    opts = ("CONFIG_GOODIX_FINGERPRINT", "CONFIG_INPUT_FINGERPRINT",
            "CONFIG_QCOM_QSEECOM", "CONFIG_QCOMTEE", "CONFIG_QCOM_SCM", "CONFIG_TEE")
    config = dict(re.findall(r"^(CONFIG_[A-Z0-9_]+)=(.+)$", args.kernel_config.read_text(), re.M))
    print(json.dumps({"scope": "offline evidence; no runtime, enrollment or security class proof",
                      "vendor": inventory(args.vendor_tree),
                      "board": [board(path) for path in args.board],
                      "kernel_config": {k: config.get(k, "not set or not present") for k in opts}},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
