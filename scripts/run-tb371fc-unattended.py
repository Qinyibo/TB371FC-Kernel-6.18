#!/usr/bin/env python3
"""One recovery-only queue, with a bounded stop on loss of the tablet."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import time

ARCHIVE_SERIAL = "HA1YBASN"
ORIGINAL_ANDROID = "OPD2413_15.0.1.801(CN01)"
BACKUP_SHA = "2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7"
CAPACITY = 100 * 1024**2
STAGE1 = "TB371FC-R108-STAGE1"
STAGE2 = "TB371FC-LINUX618-DIAG"
COMMANDS = ("keepalive", "shell iomem", "shell fdt", "read-head boot_a", "read-head boot_a")
BLOCK_RESULT = rb"TB371FC BLOCK_READ boot_a offset=0 bytes=4096 sha256=([0-9a-f]{64})"


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_image(path, expected, exact_size=False):
    size = path.stat().st_size
    if not 4096 < size <= CAPACITY or (exact_size and size != CAPACITY):
        raise ValueError(f"Invalid recovery image size: {size}")
    with path.open("rb") as stream:
        header = stream.read(4096)
    if header[:8] != b"ANDROID!" or int.from_bytes(header[40:44], "little") != 2:
        raise ValueError(f"Expected Android boot header v2: {path}")
    if sha256(path) != expected:
        raise ValueError(f"Recovery image hash mismatch: {path}")


def run(tool, serial, *arguments, timeout=4):
    try:
        result = subprocess.run([tool, "-s", serial, *arguments], capture_output=True,
                                text=True, errors="replace", timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        if arguments and arguments[0] == "flash":
            raise
        return -1, ""
    return result.returncode, result.stdout + result.stderr


def require(result, action):
    rc, output = result
    if rc:
        raise RuntimeError(f"{action} failed ({rc}): {output.strip()}")
    return output


def fastboot_variable(args, key):
    rc, output = run(args.fastboot, args.serial, "getvar", key)
    match = re.search(rf"(?m)^\s*(?:\(bootloader\)\s*)?{re.escape(key)}:\s*(\S+)", output)
    return match[1] if rc == 0 and match else None


def is_fastboot(args):
    try:
        result = subprocess.run([args.fastboot, "devices"], capture_output=True,
                                text=True, errors="replace", timeout=3, check=False)
    except subprocess.TimeoutExpired:
        return False
    return result.returncode == 0 and any(
        line.split()[:1] == [args.serial] for line in result.stdout.splitlines()
    )


def verify_fastboot(args):
    expected = {"product": "spinel", "serialno": args.serial, "current-slot": "a",
                "is-userspace": "no", "unlocked": "yes"}
    actual = {key: fastboot_variable(args, key) for key in expected}
    size = fastboot_variable(args, "partition-size:recovery_a")
    if actual != expected or size is None or int(size, 0) != CAPACITY:
        raise RuntimeError(f"Fastboot preflight failed: {actual}, recovery_a={size}")
    return {**actual, "recovery_a_size": CAPACITY}


def android_ready(args):
    if run(args.adb, args.serial, "get-state")[1].strip() != "device":
        return False
    checks = {"sys.boot_completed": "1", "ro.boot.slot_suffix": "_a", "ro.boot.serialno": args.serial}
    checks["ro.build.display.id"] = args.android_build
    for key, expected in checks.items():
        if run(args.adb, args.serial, "shell", "getprop", key)[1].strip() != expected:
            return False
    return True


def from_android(args):
    require(run(args.adb, args.serial, "reboot", "bootloader"), "ADB return to bootloader")


def rollback_evidence(args, digest):
    return {"serial": args.serial, "slot": "a", "partition": "recovery_a",
            "source": args.android_build, "bytes": CAPACITY, "sha256": digest}


def select_rollback(args):
    if args.backup is None:
        args.backup_digest = None
        return
    args.backup = args.backup.resolve(strict=True)
    if args.backup_evidence:
        evidence = json.loads(args.backup_evidence.read_text(encoding="utf-8"))
        if not isinstance(evidence, dict):
            raise ValueError("Expected a recovery backup evidence object")
        digest = evidence.get("sha256")
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise ValueError("Invalid recovery backup evidence hash")
        if evidence != rollback_evidence(args, digest):
            raise ValueError("Recovery backup evidence does not belong to this device and slot")
    else:
        if args.serial != ARCHIVE_SERIAL:
            raise ValueError(f"The archived v37 recovery belongs to {ARCHIVE_SERIAL}; "
                             "capture this tablet's own recovery_a first")
        digest = BACKUP_SHA
    verify_image(args.backup, digest, exact_size=True)
    args.backup_digest = digest


def read_recovery(args, stream):
    root = run(args.adb, args.serial, "shell", "id", "-u")
    read_image = "dd if=/dev/block/by-name/recovery_a bs=1048576 count=100 2>/dev/null"
    # exec-out shares the remote streams. Keep dd's status off the image bytes
    # for root TWRP just as for the su path on Android.
    if root[0] == 0 and root[1].strip() == "0":
        remote = (read_image,)
    else:
        root = run(args.adb, args.serial, "shell", "su -c 'id -u'", timeout=8)
        if root[0] != 0 or root[1].strip() != "0":
            raise RuntimeError("This tablet's original Android ADB session lacks authorized root readback")
        remote = (f"su -c '{read_image}'",)
    try:
        result = subprocess.run([args.adb, "-s", args.serial, "exec-out", *remote],
                                stdout=stream, stderr=subprocess.PIPE, timeout=120, check=False)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Read-only recovery_a capture timed out") from exc
    if result.returncode:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Read-only recovery_a capture failed: {message}")


def capture_rollback(args):
    image = args.out / "recovery-original.img"
    partial = args.out / "recovery-original.partial"
    with partial.open("xb") as stream:
        read_recovery(args, stream)
    if partial.stat().st_size != CAPACITY:
        raise ValueError(f"Recovery capture has {partial.stat().st_size} bytes, expected {CAPACITY}")
    digest = sha256(partial)
    verify_image(partial, digest, exact_size=True)
    if not android_ready(args):
        raise RuntimeError("Android identity or slot changed during recovery capture")
    partial.rename(image)
    (args.out / "recovery-original.json").write_text(
        json.dumps(rollback_evidence(args, digest), indent=2) + "\n", encoding="utf-8")
    args.backup = image
    args.backup_digest = digest


def await_initial_fastboot(args):
    deadline = time.monotonic() + 180
    # Establish the original system return path before the first write.
    if is_fastboot(args):
        verify_fastboot(args)
        require(run(args.fastboot, args.serial, "reboot"), "Boot original system for ADB preflight")
    while time.monotonic() < deadline:
        if android_ready(args):
            if args.capture_backup:
                capture_rollback(args)
            from_android(args)
            deadline = time.monotonic() + 180
            break
        time.sleep(2)
    else:
        raise RuntimeError("Original-system ADB fallback was not established. No recovery was written.")
    while time.monotonic() < deadline:
        if is_fastboot(args):
            return verify_fastboot(args)
        time.sleep(2)
    raise RuntimeError("The ADB test did not return to authenticated Fastboot. No recovery was written.")


def write_recovery(args, image, expected):
    verify_fastboot(args)
    verify_image(image, expected, exact_size=(image == args.backup))
    return require(run(args.fastboot, args.serial, "flash", "recovery_a", str(image), timeout=120),
                   "recovery_a write")


def verify_restored_recovery(args):
    with tempfile.TemporaryFile() as stream:
        read_recovery(args, stream)
        size = stream.seek(0, 2)
        stream.seek(0)
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if size != CAPACITY or digest != args.backup_digest:
        raise RuntimeError(f"Restored recovery_a does not match its backup: {size} bytes, {digest}")
    evidence = rollback_evidence(args, digest)
    (args.out / "restored-recovery-readback.json").write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8")


def restore_original(args):
    preflight = verify_fastboot(args)
    preflight["battery-soc-ok"] = fastboot_variable(args, "battery-soc-ok")
    preflight["battery-voltage"] = fastboot_variable(args, "battery-voltage")
    (args.out / "restore-preflight.json").write_text(json.dumps(preflight, indent=2) + "\n")
    if preflight["battery-soc-ok"] != "yes":
        raise RuntimeError("Fastboot did not confirm sufficient battery for recovery_a restoration")
    (args.out / "restore.txt").write_text(write_recovery(args, args.backup, args.backup_digest))
    require(run(args.fastboot, args.serial, "reboot"), "Boot the restored recovery or ColorOS")

    readback_done = False
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        if android_ready(args):
            if not readback_done:
                verify_restored_recovery(args)
            (args.out / "coloros-boot.json").write_text(json.dumps({
                "serial": args.serial, "slot": "a", "build": args.android_build,
                "boot_completed": True,
            }, indent=2) + "\n")
            print("Original recovery_a readback and ColorOS boot verified.", flush=True)
            return 0
        state = run(args.adb, args.serial, "get-state")[1].strip()
        if not readback_done and state == "recovery":
            slot = require(run(args.adb, args.serial, "shell", "getprop", "ro.boot.slot_suffix"),
                           "Read recovery slot").strip()
            if slot and slot != "_a":
                raise RuntimeError(f"Recovery reported an unexpected slot: {slot}")
            verify_restored_recovery(args)
            readback_done = True
            require(run(args.adb, args.serial, "reboot"), "Reboot from restored TWRP into ColorOS")
            deadline = time.monotonic() + 180
        time.sleep(2)
    raise RuntimeError("Recovery was restored, but the expected ColorOS boot was not confirmed")


def capture_runtime_memory(buffer, directory):
    for label, filename in ((b"IOMEM", "r108-iomem.txt"), (b"FDT", "r108-runtime.dtb")):
        pattern = rb"TB371FC " + label + rb" BEGIN\n(.*?)\nTB371FC " + label + rb" END"
        match = re.search(pattern, buffer, re.S)
        if match is None:
            continue
        data = match[1] + b"\n"
        if label == b"FDT":
            data = base64.b64decode(b"".join(data.split()), validate=True)
            if data[:4] != bytes.fromhex("d00dfeed") or int.from_bytes(data[4:8], "big") != len(data):
                raise ValueError("Stage-1 FDT readback is malformed")
        (directory / filename).write_bytes(data)


def timeline(args, directory, need_read, serial_module, ports):
    deadline = time.monotonic() + 180
    hard_stop = time.monotonic() + 420
    triggered = False
    entered_stage2 = False
    asked_return = False
    sent_adb = False
    cursor = 0
    replies = 0
    report = b""
    r108 = b""
    port = None
    identity = None
    saw_disappear = False
    started = time.monotonic()
    last_transport_probe = started - 2
    try:
        with (directory / "cdc.log").open("ab") as out:
            while time.monotonic() < min(deadline, hard_stop):
                phase = STAGE2 if triggered else STAGE1
                devices = [p for p in ports.comports()
                           if p.vid == 0x1d6b and p.pid == 0x0104
                           and p.serial_number in (phase, "", None)
                           and (args.port is None or p.device == args.port)]
                if len(devices) == 1:
                    current = (devices[0].device, phase)
                    try:
                        if port is None or identity != current:
                            if port is not None:
                                port.close()
                            port = serial_module.Serial(current[0], 115200, timeout=0.15, write_timeout=2)
                            identity = current
                        chunk = port.read(65536)
                        out.write(chunk)
                        out.flush()
                        if phase == STAGE1:
                            r108 += chunk
                            normalized = r108.replace(b"\r\n", b"\n")
                            ready = b"6.18 handoff ready: waiting for one host trigger" in normalized
                            memory_ok = not need_read or b"TB371FC FDT END" in normalized
                            if ready and memory_ok and b"online CPUs: 0\n" in normalized:
                                if need_read:
                                    capture_runtime_memory(normalized, directory)
                                port.write(b"TB371FC-LINUX618\n")
                                port.flush()
                                time.sleep(0.5)
                                triggered = True
                                deadline = time.monotonic() + 180
                        else:
                            if b"TB371FC-R108-STAGE1" in chunk and b"TB371FC-LINUX618-DIAG" not in report:
                                continue
                            report += chunk
                            if not entered_stage2 and b"TB371FC-LINUX618-DIAG END" in report:
                                entered_stage2 = True
                                deadline = time.monotonic() + 180
                            if entered_stage2:
                                replies = report.count(b"TB371FC REPLY END")
                                commands = COMMANDS if need_read else ("keepalive",)
                                if cursor == replies and cursor < len(commands):
                                    port.write(commands[cursor].encode("ascii") + b"\n")
                                    cursor += 1
                                if replies >= len(commands) and not asked_return:
                                    if need_read:
                                        port.write(b"reboot bootloader\n")
                                    asked_return = True
                                    deadline = time.monotonic() + 180
                    except (OSError, serial_module.SerialException):
                        if port is not None:
                            port.close()
                        port = None
                now = time.monotonic()
                if now - last_transport_probe < 1.5:
                    time.sleep(0.1)
                    continue
                last_transport_probe = now
                fastboot = is_fastboot(args)
                if not fastboot:
                    saw_disappear = True
                if fastboot and (saw_disappear or time.monotonic() - started > 12):
                    verify_fastboot(args)
                    break
                if not sent_adb and android_ready(args):
                    from_android(args)
                    sent_adb = True
                    deadline = time.monotonic() + 180
                time.sleep(0.3)
            else:
                return {"status": "STOP_DEVICE_OFFLINE", "triggered": triggered,
                        "stage2_report": entered_stage2, "adb_return": sent_adb}
    finally:
        if port is not None:
            port.close()
    log = report.replace(b"\r\n", b"\n")
    cpus = re.search(rb"(?m)^online CPUs: 0-7\s*$", log) is not None
    wdt = b"hardware watchdog armed" in log
    disks = all(re.search(rb"(?m)^\s+\d+\s+\d+\s+\d+\s+" + name + rb"\s*$", log)
                for name in (b"sda", b"sdb", b"sdc", b"sdd", b"sde", b"sdf"))
    digests = re.findall(BLOCK_RESULT, log)
    stable = len(digests) == 2 and digests[0] == digests[1]
    passed = entered_stage2 and asked_return and cpus and disks and wdt and (not need_read or stable)
    return {"status": "VERIFIED_ON_DEVICE" if passed else "RETURNED_WITH_INCOMPLETE_TEST",
            "stage2_report": entered_stage2, "eight_cpus": cpus, "six_luns": disks,
            "watchdog_armed": wdt, "adb_return": sent_adb,
            "boot_head_sha256": digests[0].decode() if stable else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", required=True)
    parser.add_argument("--fastboot", required=True)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--port", help="Optional additional filter for the expected CDC port")
    rollback = parser.add_mutually_exclusive_group(required=True)
    rollback.add_argument("--backup", type=Path, help="Existing verified original recovery_a image")
    rollback.add_argument("--capture-backup", action="store_true",
                          help="Read this tablet's original recovery_a from authorized ColorOS ADB")
    parser.add_argument("--backup-evidence", type=Path, help="Serial-bound JSON from an earlier capture")
    parser.add_argument("--android-build", default=ORIGINAL_ANDROID,
                        help="Expected ColorOS ro.build.display.id for original-system ADB fallback")
    parser.add_argument("--out", type=Path, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--candidate", nargs=3, metavar=("PROFILE", "IMAGE", "SHA256"), action="append")
    action.add_argument("--restore-original", action="store_true",
                        help="Restore the verified original TWRP, read back recovery_a, and verify ColorOS")
    parser.add_argument("--execute", action="store_true", help="Execute the selected recovery-only action")
    args = parser.parse_args()
    if args.capture_backup and args.backup_evidence:
        parser.error("--backup-evidence is for an existing --backup")
    if args.restore_original and args.capture_backup:
        parser.error("--restore-original requires an existing --backup")
    select_rollback(args)
    if args.restore_original:
        if not args.execute:
            print("Verified the existing recovery_a backup offline.")
            return 0
        args.out.mkdir()
        return restore_original(args)
    profiles = [row[0] for row in args.candidate]
    if profiles not in (["a"], ["a", "b"], ["a", "b", "full"]):
        parser.error("Queue must begin with A and proceed in order to B and full RAM.")
    for profile, image, digest in args.candidate:
        if re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            parser.error(f"Invalid SHA-256 for {profile}")
        verify_image(Path(image), digest)
    if not args.execute:
        print("Offline image checks passed. Capture, when selected, requires --execute.")
        return 0
    import serial
    from serial.tools import list_ports

    args.out.mkdir()
    initial = await_initial_fastboot(args)
    (args.out / "initial-preflight.json").write_text(json.dumps(initial, indent=2) + "\n")
    verify_image(args.backup, args.backup_digest, exact_size=True)
    for profile, image, digest in args.candidate:
        out = args.out / profile
        out.mkdir()
        (out / "image.json").write_text(json.dumps({"path": image, "sha256": digest}) + "\n")
        (out / "flash.txt").write_text(write_recovery(args, Path(image), digest))
        require(run(args.fastboot, args.serial, "reboot", "recovery"), "Recovery reboot")
        result = timeline(args, out, profile != "a", serial, list_ports)
        (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        print(profile, result["status"], flush=True)
        if result["status"] == "STOP_DEVICE_OFFLINE":
            return 2
        if result["status"] != "VERIFIED_ON_DEVICE":
            break
    (args.out / "restore.txt").write_text(write_recovery(args, args.backup, args.backup_digest))
    print("Original recovery_a restored. Device left in authenticated Fastboot.", flush=True)
    return 0 if result["status"] == "VERIFIED_ON_DEVICE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
