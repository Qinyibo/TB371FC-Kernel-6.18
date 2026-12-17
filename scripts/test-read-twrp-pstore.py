"""Regression checks for readback attribution and missing pstore interfaces."""
import io
import json
from pathlib import Path
import runpy
import subprocess
import tarfile
import tempfile
from unittest.mock import patch

reader = runpy.run_path(str(Path(__file__).with_name("read-twrp-pstore.py")))
collect = reader["collect"]
collect_snapshot = reader["collect_snapshot"]
marker = "CONTROL-123"
for scenario, result in (("mounted", 0), ("headless", 0), ("stale", 2), ("unsupported", 2)):
    def remote(argv, **kwargs):
        cmd = argv[-1]
        replies = {"getprop ro.twrp.version": b"3.7.1", "id -u": b"0",
                   "cat /proc/sys/kernel/random/boot_id": b"recovery-test",
                   "cat /proc/mounts": b"pstore /sys/fs/pstore pstore rw 0 0\n",
                   "cat /proc/filesystems": b"nodev tmpfs\n", "cat /proc/iomem": b"",
                   "dmesg": marker.encode(), "cat /sys/fs/pstore/console-ramoops-0":
                       b"old\x00log " + (marker.encode() if scenario in ("mounted", "headless") else b"other")}
        if scenario == "headless":
            replies["getprop ro.twrp.version"] = b""
            replies["get-state"] = b"recovery\n"
            replies["if test -x /system/bin/recovery; then echo yes; fi"] = b"yes\n"
        if scenario == "unsupported":
            replies["cat /proc/mounts"] = b""
        if cmd.startswith("if test -r "):
            data = b""
        elif cmd.startswith("for f in /sys/fs/pstore/"):
            data = b"console-ramoops-0\n"
        else:
            data = replies[cmd]
        return subprocess.CompletedProcess(argv, 0, stdout=data, stderr=b"")

    with tempfile.TemporaryDirectory() as tmp, patch("subprocess.run", remote):
        dest = Path(tmp) / "readback"
        assert collect(["adb", "-s", "test"], dest, marker) == result
        if scenario in ("mounted", "headless"):
            assert (dest / "pstore-console-ramoops-0").read_bytes() == b"old\x00log CONTROL-123"
    print("PASS", scenario)


previous_id = "42ce80c3-7844-4698-af85-36a4f6550c1a"
new_id = "4c34b9d5-9103-4878-af3d-a1f7e8d22e25"
for case, expected in (("match", 0), ("empty", 2), ("stale", 2), ("same-boot", None),
                       ("truncated", None), ("unmounted", 2)):
    files = {"boot-id.txt": (previous_id if case == "same-boot" else new_id).encode(),
             "mounts.txt": b"pstore /sys/fs/pstore pstore rw 0 0\n",
             "recovery-dmesg.txt": b"PMIC@SID0 Power-on reason: warm boot\n" + marker.encode(),
             "pstore-status.txt": b"mounted\n"}
    if case in ("match", "stale"):
        files["pstore-console-ramoops-0"] = b"binary\x00" + (marker.encode() if case == "match" else b"old")
    if case == "unmounted":
        files.update({"mounts.txt": b"tmpfs /tmp tmpfs rw 0 0\n", "pstore-status.txt": b"unavailable\n"})
    packed = io.BytesIO()
    with tarfile.open(fileobj=packed, mode="w") as archive:
        for name, data in files.items():
            entry = tarfile.TarInfo("./" + name)
            entry.size = len(data)
            archive.addfile(entry, io.BytesIO(data))
    raw = packed.getvalue()
    if case == "truncated":
        raw = raw[:-1]
    with tempfile.TemporaryDirectory() as tmp, patch("subprocess.run", return_value=
            subprocess.CompletedProcess([], 0, stdout=raw, stderr=b"")) as transfer:
        out = Path(tmp) / "snapshot"
        try:
            assert collect_snapshot(["adb", "-s", "test"], out, previous_id, marker) == expected
        except ValueError:
            assert expected is None and not out.exists()
        else:
            report = json.loads((out / "manifest.json").read_text())
            assert report["recovery_boot_id"] == new_id and report["marker_boot_id"] == previous_id
            assert bool(report["marker_sources"]) == (case == "match")
            assert report["pstore_available"] == (case != "unmounted")
        transfer.assert_called_once()
    print("PASS snapshot", case)
