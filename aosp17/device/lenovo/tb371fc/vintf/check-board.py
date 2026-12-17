#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the mandatory TB371FC service subset independently of checkvintf."""
import argparse
from collections import defaultdict
from pathlib import Path
import shlex
import xml.etree.ElementTree as ET

# Version, interface, vendor executable (also its Soong module name).
REQUIRED = {
    "boot": (1, "IBootControl", "android.hardware.boot-service.tb371fc"),
    "light": (3, "ILights", "android.hardware.lights-service.tb371fc"),
    "power": (7, "IPower", "android.hardware.power-service.tb371fc"),
    "thermal": (3, "IThermal", "android.hardware.thermal-service.tb371fc"),
    "usb": (4, "IUsb", "android.hardware.usb-service.tb371fc"),
    "wifi": (4, "IWifi", "android.hardware.wifi-service"),
    "wifi.supplicant": (6, "ISupplicant", "wpa_supplicant"),
}


CONTRACTS = (
    "group_vendor", "passwd_vendor", "selinux_policy_vendor",
    "vendor_compatibility_matrix.xml", "vendor_supplemental_security_patches.xml",
)


def check_selection(path):
    variables = dict(row.split("=", 1) for row in shlex.split(path.read_text()))
    modules = variables["PRODUCT_PACKAGES"].split()
    for name in (*CONTRACTS, *(svc[2] for svc in REQUIRED.values())):
        if modules.count(name) != 1:
            raise ValueError(("product selection", name, modules.count(name)))
    if variables["TARGET_PRODUCT"] != "tb371fc":
        raise ValueError("unexpected product")
    if variables["DEVICE_MANIFEST_FILE"] != "device/lenovo/tb371fc/vintf/manifest.xml":
        raise ValueError("unexpected device manifest")
    if variables["BUILD_BROKEN_VINTF_PRODUCT_COPY_FILES"] or "/inject/" in variables["PRODUCT_COPY_FILES"]:
        raise ValueError("legacy VINTF product injection")
    return variables["BOARD_SEPOLICY_VERS"]


def check_manifest(vendor, sepolicy):
    root = vendor / "etc/vintf"
    matrix = ET.parse(root / "compatibility_matrix.xml").getroot()
    if matrix.tag != "compatibility-matrix" or matrix.get("type") != "device":
        raise ValueError("missing device compatibility matrix")
    primary = ET.parse(root / "manifest.xml").getroot()
    if primary.tag != "manifest" or primary.get("type") != "device":
        raise ValueError("missing device manifest")
    if primary.get("target-level") != "202704" or primary.findtext("sepolicy/version") != sepolicy:
        raise ValueError("wrong native FCM or generated policy version")
    found = defaultdict(list)
    legacy = "vendor.qti.hardware.wifi.supplicant"
    owned = {"android.hardware." + name for name in REQUIRED}
    for hal in primary.findall("hal"):
        if hal.findtext("name") in owned | {legacy}:
            raise ValueError("these HALs must be owned by their service modules")
    for xml in sorted((root / "manifest").glob("*.xml")):
        doc = ET.parse(xml).getroot()
        if doc.tag != "manifest" or doc.get("type") != "device":
            raise ValueError(xml)
        for hal in doc.findall("hal"):
            package = hal.findtext("name")
            if package == legacy:
                raise ValueError(("legacy supplicant", xml))
            key = package.removeprefix("android.hardware.")
            if package not in owned:
                continue
            if hal.get("format") != "aidl":
                raise ValueError(("legacy interface", xml))
            if hal.findall("interface") or len(hal.findall("version")) > 1:
                raise ValueError(("expected assembled fqname form", xml))
            # AIDL version 1 is implicit in assemble_vintf output.
            version = int(hal.findtext("version", "1"))
            for instance in hal.findall("fqname"):
                found[key].append((version, instance.text))
    for name, (version, iface, _) in REQUIRED.items():
        if found[name] != [(version, iface + "/default")]:
            raise ValueError(("fragment set", name, found[name]))


def check_install(vendor, sepolicy):
    if (vendor / "etc/selinux/plat_sepolicy_vers.txt").read_text().strip() != sepolicy:
        raise ValueError("installed vendor policy differs from board")
    services = defaultdict(list)
    names = defaultdict(list)
    for rc in sorted((vendor / "etc/init").glob("*.rc")):
        for line in rc.read_text().splitlines():
            words = line.split()
            if words and words[0] == "service":
                names[words[1]].append(words[2])
                services[words[2]].append((words[1], rc.name))
    for _, _, binary in REQUIRED.values():
        name = "/vendor/bin/hw/" + binary
        path = vendor / "bin/hw" / binary
        if len(services[name]) != 1 or not path.is_file() or path.is_symlink():
            raise ValueError(("service installation", name, services[name]))
        if names[services[name][0][0]] != [name]:
            raise ValueError(("duplicate init name", name))
        with path.open("rb") as stream:
            header = stream.read(20)
        if (not path.stat().st_mode & 0o111 or header[:6] != b"\x7fELF\x02\x01"
                or header[18:20] != b"\xb7\x00"):
            raise ValueError(("not executable AArch64", name))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=["metadata", "installed"])
    ap.add_argument("dumpvars", type=Path)
    ap.add_argument("vendor", type=Path)
    args = ap.parse_args()
    policy = check_selection(args.dumpvars)
    check_manifest(args.vendor, policy)
    if args.mode == "installed":
        check_install(args.vendor, policy)
    print(args.mode, "mandatory services:", len(REQUIRED), "policy:", policy)
