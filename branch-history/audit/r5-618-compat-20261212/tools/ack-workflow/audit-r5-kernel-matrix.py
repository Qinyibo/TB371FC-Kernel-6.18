#!/usr/bin/env python3
"""Audit the kernel versions declared by the exact R5 framework images."""

import argparse
from pathlib import Path
import re
import xml.etree.ElementTree as ET


FRAMEWORK_PARTITIONS = ("system", "system_ext", "product")
DEVICE_PARTITIONS = ("vendor", "odm")
CONFIG_KEYS = (
    "ANDROID_BINDER_IPC", "ANDROID_BINDERFS", "BLK_DEV_DM", "DM_VERITY",
    "DM_DEFAULT_KEY", "EXT4_FS", "F2FS_FS", "BLK_INLINE_ENCRYPTION",
    "BLK_INLINE_ENCRYPTION_FALLBACK", "FS_ENCRYPTION", "FS_ENCRYPTION_INLINE_CRYPT",
    "SCSI_UFS_CRYPTO", "USB_CONFIGFS_F_FS", "DRM_MSM", "QCOM_KGSL",
    "ION", "DMABUF_HEAPS",
)


def kernel_version(value):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", value)
    if match is None:
        raise ValueError(f"expected kernel major.minor.patch, got {value!r}")
    return tuple(map(int, match.groups()))


def read_config(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    header = next(line for line in lines if line.startswith("# Linux/arm64 "))
    version = kernel_version(header.split()[2])
    values = {}
    for line in lines:
        if line.startswith("CONFIG_"):
            key, _, value = line.partition("=")
            values[key[7:]] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            values[line.split()[1][7:]] = "n"
    return version, values


def audit(root, baseline, candidate):
    kernel_entries = []
    for partition in FRAMEWORK_PARTITIONS:
        directory = root / partition / "vintf"
        if not directory.is_dir():
            raise ValueError(f"missing inspected partition: {partition}")
        xml_files = sorted(directory.glob("*.xml"))
        print(f"{partition}: {len(xml_files)} top-level XML files")
        for matrix in xml_files:
            document = ET.parse(matrix).getroot()
            if document.tag != "compatibility-matrix" or document.get("type") != "framework":
                continue
            level = document.get("level", "unspecified")
            entries = {(kernel.get("level", level), kernel_version(kernel.attrib["version"]))
                       for kernel in document.findall("kernel")}
            minimums = [".".join(map(str, version)) for version in sorted({version for _, version in entries})]
            print(f"  {matrix.name} level={level}: {', '.join(minimums) or '-'}")
            kernel_entries.extend(sorted(entries))
    if not kernel_entries:
        raise ValueError("no kernel entries found in the inspected framework matrices")

    for partition in DEVICE_PARTITIONS:
        directory = root / partition / "vintf"
        if not directory.is_dir():
            raise ValueError(f"missing inspected partition: {partition}")
        for manifest in sorted(directory.glob("manifest*.xml")):
            document = ET.parse(manifest).getroot()
            if document.tag != "manifest" or document.get("type") != "device":
                continue
            kernel = document.find("kernel")
            kernel_level = kernel.get("target-level", "unspecified") if kernel is not None else "unspecified"
            print(f"{partition}/{manifest.name}: target-level={document.get('target-level', 'unspecified')} "
                  f"kernel-target-level={kernel_level}")

    configs = {}
    for label, path in (("R5", baseline), ("6.18", candidate)):
        version, configs[label] = read_config(path)
        if (label == "R5" and version[:2] != (4, 19)) or (label == "6.18" and version[:2] != (6, 18)):
            raise ValueError(f"{label}: unexpected config release {version}")
        matching = sorted({f"{level}@{'.'.join(map(str, minimum))}" for level, minimum in kernel_entries
                           if minimum[:2] == version[:2] and minimum <= version})
        found = ", ".join(matching) or "NONE"
        print(f"{label} {'.'.join(map(str, version))} declared x.y and minimum patch: {found}")
    print("Selected built-in/disabled configuration comparison (absent means no config entry):")
    for key in CONFIG_KEYS:
        print(f"  CONFIG_{key}: R5={configs['R5'].get(key, 'absent')} "
              f"6.18={configs['6.18'].get(key, 'absent')}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vintf_root", type=Path, help="directory containing PARTITION/vintf folders")
    parser.add_argument("r5_config", type=Path)
    parser.add_argument("candidate_config", type=Path)
    args = parser.parse_args()
    audit(args.vintf_root, args.r5_config, args.candidate_config)


if __name__ == "__main__":
    main()
