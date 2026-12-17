#!/usr/bin/env python3
"""Prepare the first-stage mount files and measure the baseline UFS layout."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile

from prepare import BASE_BOOT, BASE_COMMIT, BASE_VENDOR, PORT, ROOT, digest

sys.path.insert(0, str(ROOT / "scripts/los23/host"))
from make_super_and_vbmeta import (LP_ALIGNMENT as ALIGNMENT, LP_BLOCK_SIZE as BLOCK_SIZE,
    LP_GROUP_MAX_SIZE as GROUP_SIZE, LP_METADATA_MAX_SIZE, LP_SLOT_COUNT, LP_SUPER_SIZE as SUPER_SIZE)

GROUP = "qti_dynamic_partitions_a"
NAMES = ("system", "vendor", "system_ext", "product")
BOOT_FSTAB = "/firmware/android/fstab"
DEFAULT_FSMGR = "wait,slotselect,logical,first_stage_mount"


def filesystem(path):
    if not path.is_file():
        raise ValueError(f"missing raw image {path}")
    with path.open("rb") as stream:
        stream.seek(1024)
        erofs = stream.read(4) == struct.pack("<I", 0xE0F5E1E2)
        stream.seek(1024 + 56)
        ext4 = stream.read(2) == b"\x53\xef"
    if erofs and ext4:
        raise ValueError(f"ambiguous filesystem signature in {path}")
    if erofs:
        return "erofs"
    if ext4:
        return "ext4"
    raise ValueError(f"no supported filesystem signature in {path}")


def inspect_image(name, path, sha, expected_size=None):
    size = path.stat().st_size
    if not size or size % BLOCK_SIZE or (expected_size is not None and size != expected_size):
        raise ValueError(f"invalid raw image size for {name}: {size}")
    actual = digest(path)
    if actual != sha:
        raise ValueError(f"SHA-256 mismatch for {name}")
    fs = filesystem(path)
    if fs != "erofs":
        raise ValueError(f"expected EROFS for {name}, got {fs}")
    return {"name": name, "path": str(path.resolve()), "sha256": actual,
            "bytes": size, "fs": fs}


def layout(images):
    cursor = ALIGNMENT
    result = []
    for image in images:
        cursor = (cursor + ALIGNMENT - 1) // ALIGNMENT * ALIGNMENT
        result.append({**image, "partition": f"{image['name']}_a", "offset": cursor})
        cursor += image["bytes"]
    if cursor > SUPER_SIZE or sum(i["bytes"] for i in images) > GROUP_SIZE:
        raise ValueError("images exceed the validated TB371FC super geometry")
    return result


def mount_rows(images):
    if tuple(image["name"] for image in images) != NAMES:
        raise ValueError("unexpected partition set or order")
    return [
        ("/dev/block/by-name/misc", "/misc", "emmc", "defaults", "defaults"),
        ("/dev/block/by-name/metadata", "/metadata", "ext4", "noatime,nosuid,nodev",
         "wait,first_stage_mount,formattable"),
        *((image["name"], f"/{image['name']}", image["fs"], "ro", DEFAULT_FSMGR)
          for image in images),
    ]


def dt_overlay(rows):
    data = ["/dts-v1/;", "/plugin/;", "", "/ {", "    fragment@0 {",
            f'        target-path = "{BOOT_FSTAB}";', "        __overlay__ {"]
    for source, mount, fs, options, flags in rows:
        data.extend([f"            {mount[1:]} {{",
                     f'                dev = "{source}";',
                     f'                type = "{fs}";',
                     f'                mnt_flags = "{options}";',
                     f'                fsmgr_flags = "{flags}";',
                     "            };"])
    return "\n".join([*data, "        };", "    };", "};", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="INPUTS.json from prepare.py")
    parser.add_argument("--base-vendor", type=Path, required=True, help="raw vendor from LOS v3")
    parser.add_argument("--out", type=Path, required=True, help="a new directory")
    args = parser.parse_args()
    inputs = json.loads(args.inputs.read_text())
    manifest = json.loads((PORT / "manifest/target-ota.json").read_text())
    if inputs["base_commit"] != BASE_COMMIT or inputs["ota"]["sha256"] != manifest["archive_sha256"]:
        raise ValueError("prepared inputs differ from the frozen base or pinned OTA")
    images = []
    for name in NAMES:
        if name == "vendor":
            images.append(inspect_image(name, args.base_vendor, BASE_VENDOR))
        else:
            record = inputs["images"][name]
            if record["role"] != "userspace_input":
                raise ValueError(f"{name} is not a prepared userspace input")
            images.append(inspect_image(name, Path(record["path"]), record["sha256"], record["size"]))
    parts = layout(images)
    rows = mount_rows(images)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.out.exists() or args.out.is_symlink():
        raise FileExistsError(f"output already exists: {args.out}")
    with tempfile.TemporaryDirectory(prefix=".mount-plan-", dir=args.out.parent) as temporary:
        stage = Path(temporary) / "plan"
        stage.mkdir()
        files = {"fstab.tb371fc": "\n".join(" ".join(row) for row in rows) + "\n",
                 "ufs-mounts-overlay.dts": dt_overlay(rows)}
        for name, value in files.items():
            (stage / name).write_text(value)
        report = {
            "status": "BUILD_ONLY",
            "flashable": False,
            "device": "TB371FC",
            "slot": "a",
            "base_boot_sha256": BASE_BOOT,
            "super_bytes": SUPER_SIZE,
            "metadata_slots": LP_SLOT_COUNT,
            "metadata_size": LP_METADATA_MAX_SIZE,
            "alignment": ALIGNMENT,
            "group": GROUP,
            "group_max_bytes": GROUP_SIZE,
            "layout_bytes_after_last_partition": SUPER_SIZE - (parts[-1]["offset"] + parts[-1]["bytes"]),
            "partitions": parts,
            "files": {key: hashlib.sha256(value.encode()).hexdigest() for key, value in files.items()},
            "scope": "Mount and size trial only. No system edits, data mount, boot, vbmeta or super output.",
        }
        (stage / "UFS-PLAN.json").write_text(json.dumps(report, indent=2) + "\n")
        stage.rename(args.out)


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError) as error:
        sys.exit(str(error))
