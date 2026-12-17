#!/usr/bin/env python3
"""Inventory VINTF declarations and SELinux inputs in the prepared EROFS images."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

from prepare import BASE_COMMIT, BASE_VENDOR, digest

CODEC2_COMPONENT = "1b5ce456b7bf8b2e780acebd7a76eb4cd1b9d3163224ccbf0a12f0638d985bdc"
V4L2 = "/tb371fc-c2-v4l2"
ELF_PATHS = (
    "/bin/hw/android.hardware.gatekeeper@1.0-service-qti",
    "/bin/hw/android.hardware.security.keymint-service",
    "/bin/hw/android.hardware.composer.hwc3-service.drm",
    f"{V4L2}/bin/hw/android.hardware.media.c2-service-v4l2",
    f"{V4L2}/lib64/libv4l2_codec2_components.so",
)
ENTRY = re.compile(r"\s*(\d+)\s+(\d+)\s+([^/\s]+)\s*")


class Erofs:
    def __init__(self, tool, image):
        self.tool = tool
        self.image = image

    def read(self, option, path):
        cmd = [self.tool, option, f"--path={path}", self.image]
        result = subprocess.run(cmd, capture_output=True, check=False)
        if result.returncode:
            raise ValueError(f"{self.image.name} {path}: {result.stderr.decode(errors='replace').strip()}")
        return result.stdout

    def entries(self, path):
        result = {}
        for line in self.read("--ls", path).decode().splitlines():
            match = ENTRY.fullmatch(line)
            if match:
                _, kind, name = match.groups()
                result[name] = int(kind)
        if not {".", ".."} <= result.keys():
            raise ValueError(f"could not parse directory listing for {self.image.name}:{path}")
        return result

    def xml(self, path):
        data = self.read("--cat", path)
        root = ET.fromstring(data)
        hals = []
        for hal in root.findall("hal"):
            hals.append({
                "name": hal.findtext("name"),
                "format": hal.get("format", "hidl"),
                "override": hal.get("override"),
                "optional": hal.get("optional"),
                "versions": [v.text for v in hal.findall("version")],
                "fqnames": [v.text for v in hal.findall("fqname")],
                "interfaces": [
                    {"name": i.findtext("name"), "instances": [v.text for v in i.findall("instance")],
                     "regex_instances": [v.text for v in i.findall("regex-instance")]}
                    for i in hal.findall("interface")
                ],
            })
        return {"path": path, "sha256": hashlib.sha256(data).hexdigest(), "element": root.tag,
                "attributes": root.attrib, "hals": hals,
                "vendor_ndk_versions": [v.text for v in root.findall("vendor-ndk/version")],
                "system_sdk_versions": [v.text for v in root.findall("system-sdk/version")]}

    def vintf(self, directory):
        parent = self.entries(directory)
        paths = [f"{directory}/{name}" for name, kind in parent.items() if kind == 1 and name.endswith(".xml")]
        if parent.get("manifest") == 2:
            folder = f"{directory}/manifest"
            paths.extend(f"{folder}/{name}" for name, kind in self.entries(folder).items()
                         if kind == 1 and name.endswith(".xml"))
        return [self.xml(p) for p in sorted(paths)]


def elf_samples(vendor, tool):
    samples = {}
    with tempfile.TemporaryDirectory(prefix="c17-elf-") as directory:
        scratch = Path(directory) / "sample.elf"
        for path in ELF_PATHS:
            scratch.write_bytes(vendor.read("--cat", path))
            sha = digest(scratch)
            if path == ELF_PATHS[-1] and sha != CODEC2_COMPONENT:
                raise ValueError("Codec2 component SHA-256 mismatch")
            inspected = subprocess.check_output([tool, "-h", "-d", scratch], text=True)
            fields = dict(re.findall(r"^\s*(Class|Machine):[ \t]*(.+)$", inspected, re.M))
            samples[path] = {"sha256": sha, "class": fields["Class"], "machine": fields["Machine"],
                             "needed": re.findall(r"\(NEEDED\).*?\[([^\]]+)\]", inspected),
                             "runpath": re.findall(r"\(RUNPATH\).*?\[([^\]]+)\]", inspected)}
    return samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="INPUTS.json produced by prepare.py")
    parser.add_argument("--base-vendor", type=Path, required=True, help="raw EROFS vendor from LOS V3")
    parser.add_argument("--dump-erofs", required=True, help="path to dump.erofs with --ls and --cat")
    parser.add_argument("--llvm-readelf", help="also inventory direct DT_NEEDED dependencies")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.inputs.read_text())
    if manifest["base_commit"] != BASE_COMMIT:
        raise ValueError("prepared inputs use a different frozen base")
    if digest(args.base_vendor) != BASE_VENDOR:
        raise ValueError("LOS V3 vendor SHA-256 mismatch")
    base = Erofs(args.dump_erofs, args.base_vendor)
    audited = {}
    for name in ("system", "system_ext", "product", "vendor"):
        record = manifest["images"][name]
        image = Path(record["path"])
        if digest(image) != record["sha256"]:
            raise ValueError(f"prepared image SHA-256 mismatch for {name}")
        audited[name] = Erofs(args.dump_erofs, image)
    system = audited["system"]
    vnd_policy = "/etc/selinux"
    plt_policy = "/system/etc/selinux"
    version = base.read("--cat", f"{vnd_policy}/plat_sepolicy_vers.txt").decode().strip()
    if not re.fullmatch(r"\d+(?:\.\d+)?", version):
        raise ValueError(f"unexpected SELinux policy API {version!r}")
    vendor_policy = base.entries(vnd_policy)
    system_policy = system.entries(plt_policy)
    mappings = system.entries(f"{plt_policy}/mapping")
    apex = system.entries("/system/apex")
    report = {
        "status": "BUILD_ONLY",
        "scope": "static XML declarations and file presence; excludes APEX and SKU/ODM merges",
        "base_vendor_sha256": BASE_VENDOR,
        "target_images": {name: manifest["images"][name]["sha256"] for name in audited},
        "vintf": {"tb371fc_vendor": base.vintf("/etc/vintf"),
                  **{name: erofs.vintf("/system/etc/vintf" if name == "system" else "/etc/vintf")
                     for name, erofs in audited.items()}},
        "policy": {
            "tb371fc_vendor_policy_version": version,
            "tb371fc_vendor_has_split_cil": vendor_policy.get("vendor_sepolicy.cil") == 1,
            "tb371fc_vendor_has_precompiled_policy": vendor_policy.get("precompiled_sepolicy") == 1,
            "donor_system_has_plat_policy": system_policy.get("plat_sepolicy.cil") == 1,
            "donor_system_has_required_mapping": mappings.get(f"{version}.cil") == 1,
            "donor_system_mapping_files": sorted(n for n, k in mappings.items() if k == 1 and n.endswith(".cil")),
            "donor_system_vndk_apex_entries": sorted(n for n in apex if "vndk" in n),
        },
    }
    if args.llvm_readelf:
        report["tb371fc_elf_samples"] = elf_samples(base, args.llvm_readelf)
    with args.out.open("x") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, ET.ParseError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
