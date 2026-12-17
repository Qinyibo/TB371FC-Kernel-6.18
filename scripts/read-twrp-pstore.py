#!/usr/bin/env python3
"""Collect previous-boot logs from a running TWRP to a new host directory."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
from uuid import UUID


def collect_snapshot(adb, output, previous_boot_id, marker):
    required = {"boot-id.txt", "mounts.txt", "recovery-dmesg.txt", "pstore-status.txt"}
    raw = subprocess.run([*adb, "wait-for-recovery", "shell", "-T",
                          "cat /tmp/tb371fc-pstore.tar"], check=True,
                         capture_output=True, timeout=60).stdout
    if len(raw) < 1024 or len(raw) % 512 or not raw.endswith(bytes(1024)):
        raise ValueError("Truncated snapshot archive")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
        for member in archive:
            name = member.name.removeprefix("./")
            if (not member.isfile() or name in files or
                    (name not in required and not re.fullmatch(r"pstore-[a-zA-Z0-9_.-]+", name))):
                raise ValueError(f"Unexpected snapshot member: {member.name!r}")
            files[name] = archive.extractfile(member).read()
    if not required <= files.keys():
        raise ValueError(f"Incomplete snapshot: missing {sorted(required - files.keys())}")
    boot_id = UUID(files["boot-id.txt"].decode().strip())
    if boot_id == UUID(previous_boot_id):
        raise ValueError("Snapshot is from the boot that wrote the marker")
    mounted = files["pstore-status.txt"].strip()
    if mounted not in (b"mounted", b"unavailable"):
        raise ValueError("Invalid snapshot pstore status")
    mount_present = any(line.split()[1:3] == [b"/sys/fs/pstore", b"pstore"]
                        for line in files["mounts.txt"].splitlines())
    if mount_present != (mounted == b"mounted"):
        raise ValueError("Snapshot pstore status disagrees with the mount table")
    records = {name: files[name] for name in files.keys() - required}
    if records and not mount_present:
        raise ValueError("Snapshot has pstore records without the pstore mount")
    sources = sorted(name for name, data in records.items() if marker.encode() in data)
    if sources:
        state = "previous_marker_collected"
    elif records:
        state = "previous_records_without_marker"
    elif mount_present:
        state = "no_previous_records"
    else:
        state = "no_previous_log_interface"
    files["snapshot.tar"] = raw
    report = {"serial": adb[-1], "recovery_boot_id": str(boot_id),
              "marker_boot_id": str(UUID(previous_boot_id)), "marker": marker,
              "marker_sources": sources, "pstore_available": mount_present, "state": state,
              "pmic_power_on": [line for line in files["recovery-dmesg.txt"].decode(errors="replace").splitlines()
                                if "Power-on reason:" in line],
              "files": {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                        for name, data in files.items()}}
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, data in files.items():
        (output / name).write_bytes(data)
    (output / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    print(state)
    return 0 if sources else 2


def collect(adb, output, marker=None):
    def query(command):
        return subprocess.run([*adb, "shell", "-T", command], check=True,
                              capture_output=True, timeout=60).stdout

    version = query("getprop ro.twrp.version").decode().strip()
    if not version:
        # Headless TWRP never runs the UI that publishes ro.twrp.version.
        state = subprocess.check_output([*adb, "get-state"], timeout=10).strip()
        if state != b"recovery" or not query("if test -x /system/bin/recovery; then echo yes; fi").strip():
            raise ValueError("A running TWRP session is required")
        version = "headless (version property unavailable)"
    if query("id -u").strip() != b"0":
        raise ValueError("A root TWRP session is required")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    boot_id = query("cat /proc/sys/kernel/random/boot_id").strip()
    report = {"serial": adb[-1], "twrp": version, "recovery_boot_id": boot_id.decode(),
              "files": {}, "state": "incomplete"}

    def save(name, data):
        (output / name).write_bytes(data)
        report["files"][name] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    report["warnings"] = []
    mounted_here = False
    records = {}
    try:
        save("mounts.txt", query("cat /proc/mounts"))
        save("iomem.txt", query("cat /proc/iomem"))
        save("recovery-dmesg.txt", query("dmesg"))
        if query("if test -r /sys/firmware/fdt; then echo yes; fi").strip():
            save("recovery.dtb", query("cat /sys/firmware/fdt"))
        mounts = (output / "mounts.txt").read_bytes().splitlines()
        active = next((line.split()[1].decode() for line in mounts
                       if line.split()[2] == b"pstore"), None)
        if active is None and b"pstore" in query("cat /proc/filesystems").split():
            # A unique tmpfs directory avoids overlaying an existing mount.
            active = query("mktemp -d /tmp/pstore-readback.XXXXXX").decode().strip()
            if not re.fullmatch(r"/tmp/pstore-readback\.[a-zA-Z0-9]+", active):
                raise ValueError("Unexpected recovery temporary path")
            try:
                query(f"mount -t pstore -o ro pstore {active}")
            except subprocess.CalledProcessError as exc:
                report["warnings"].append("pstore mount failed: " + exc.stderr.decode(errors="replace").strip())
                query(f"rmdir {active}")
                active = None
            else:
                mounted_here = True
        report["pstore_available"] = bool(active)
        if active:
            if not re.fullmatch(r"/[a-zA-Z0-9/_.-]+", active):
                raise ValueError("Unexpected pstore mount path")
            names = query(f'for f in {active}/*; do [ -f "$f" ] && echo "${{f##*/}}"; done; true')
            for name in names.decode().splitlines():
                if not re.fullmatch(r"[a-zA-Z0-9_.-]+", name) or name in (".", ".."):
                    raise ValueError("Unexpected pstore record name")
                data = query(f"cat {active}/{name}")
                save("pstore-" + name, data)
                records["pstore-" + name] = data
        for path in ("/proc/last_kmsg", "/sys/kernel/debug/last_kmsg"):
            if query(f"if test -r {path}; then echo yes; fi").strip():
                data = query(f"cat {path}")
                save(path.strip("/").replace("/", "-"), data)
                records[path] = data
        if query("cat /proc/sys/kernel/random/boot_id").strip() != boot_id:
            raise ValueError("Recovery rebooted during collection")
        if marker is not None:
            report["marker"] = marker
            report["marker_sources"] = [name for name, data in records.items() if marker.encode() in data]
        if any(records.values()):
            report["state"] = "previous_records_collected"
        elif report["warnings"]:
            report["state"] = "partial_collection"
        elif active or records:
            report["state"] = "no_previous_records"
        else:
            report["state"] = "no_previous_log_interface"
    finally:
        try:
            if mounted_here:
                query(f"umount {active} && rmdir {active}")
        finally:
            (output / "manifest.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["state"])
    if report["warnings"] and not any(records.values()):
        return 1
    if marker and not report["marker_sources"]:
        return 2
    return 0 if any(records.values()) else 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb")
    parser.add_argument("--serial", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--marker", help="Require this unique previous-boot marker in a historical record")
    parser.add_argument("--snapshot-after", metavar="BOOT_ID",
                        help="Wait for recovery and pull its init snapshot, rejecting the marker-writing boot")
    args = parser.parse_args()
    if args.marker == "":
        parser.error("--marker must not be empty")
    if args.snapshot_after and not args.marker:
        parser.error("--snapshot-after requires --marker")
    try:
        adb = [args.adb, "-s", args.serial]
        if args.snapshot_after:
            previous_boot_id = str(UUID(args.snapshot_after))
            sys.exit(collect_snapshot(adb, args.out, previous_boot_id, args.marker))
        sys.exit(collect(adb, args.out, args.marker))
    except subprocess.CalledProcessError as exc:
        sys.exit(f"{exc}: {exc.stderr.decode(errors='replace').strip()}")
    except (OSError, ValueError, subprocess.TimeoutExpired, tarfile.TarError) as exc:
        sys.exit(str(exc))
