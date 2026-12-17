"""Host-side validation for the one TB371FC test tablet."""

import argparse
import importlib.util
import re
from pathlib import Path
from types import SimpleNamespace
import time

import serial
from serial.tools import list_ports


SCRIPTS = Path(__file__).resolve().parents[3] / "scripts"
ADB = r"D:\TB371FC\platform-tools\adb.exe"
FASTBOOT = r"D:\TB371FC\platform-tools\fastboot.exe"
SERIAL = "<DEVICE-SERIAL>"
BUILD = "OPD2413_16.0.0.210(CN01)"
BACKUP = Path(r"<HOST-HOME>\Documents\Codex\2026-11-20\new-chat-6\outputs\tb371fc-overnight-20261128\run-a-001\recovery-original.img")
BACKUP_SHA = "2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7"
END = b"TB371FC REPLY END"


def load_module(name, filename):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


runner = load_module("runner", "run-tb371fc-unattended.py")
uploader = load_module("uploader", "push-tb371fc-module.py")
device = SimpleNamespace(adb=ADB, fastboot=FASTBOOT, serial=SERIAL, android_build=BUILD, backup=BACKUP)


def await_value(timeout, callback):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        result = callback()
        if result:
            return result
        time.sleep(0.35)
    raise TimeoutError(f"Timed out after {timeout}s waiting for {callback.__name__}")


def fastboot_ready():
    return runner.verify_fastboot(device) if runner.is_fastboot(device) else None


def android_ready():
    return runner.android_ready(device)


def invoke(tool, *args, timeout=10):
    return runner.require(runner.run(tool, SERIAL, *args, timeout=timeout), " ".join(args))


def partitions_verified():
    result = invoke(
        ADB, "shell",
        "su -c 'blockdev --getsize64 /dev/block/by-name/recovery_a; sha256sum /dev/block/by-name/recovery_a'",
    ).splitlines()
    if len(result) != 2 or result[0].strip() != "104857600" or result[1].split() != [
        BACKUP_SHA, "/dev/block/by-name/recovery_a"
    ]:
        raise RuntimeError(f"Live recovery_a readback differs from the same-device backup: {result}")
    return result


def receive_reply(port, request, path, timeout=20):
    print(f"CDC > {request}", flush=True)
    port.write(request.encode("ascii") + b"\n")
    port.flush()
    reply = bytearray()
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        reply.extend(port.read(65536))
        if END in reply:
            break
        if len(reply) > 2 * 1024**2:
            raise RuntimeError("Diagnostic reply exceeds the protocol limit")
    if path is not None:
        path.write_bytes(reply)
    if END not in reply:
        raise TimeoutError(f"CDC reply timed out for {request}")
    return bytes(reply)


def wait_for_stage2(output):
    until = time.monotonic() + 110
    port = None
    port_path = None
    triggered_at = None
    stage1 = bytearray()
    stage2 = bytearray()
    next_fastboot_check = time.monotonic() + 10
    try:
        with (output / "stage1-cdc.log").open("wb") as first, (output / "stage2-cdc.log").open("wb") as second:
            while time.monotonic() < until:
                selected = [p for p in list_ports.comports() if p.vid == 0x1D6B and p.pid == 0x0104]
                if triggered_at is None:
                    selected = [p for p in selected if p.serial_number in {runner.STAGE1, None, ""}]
                if len(selected) > 1:
                    raise RuntimeError(f"Ambiguous CDC endpoints: {selected}")
                if not selected:
                    if port is not None:
                        port.close()
                        port = None
                else:
                    entry = selected[0]
                    try:
                        if port is None or entry.device != port_path:
                            if port is not None:
                                port.close()
                            port = serial.Serial(entry.device, 115200, timeout=0.12, write_timeout=2)
                            port_path = entry.device
                            print(f"CDC {entry.device} {entry.hwid}", flush=True)
                        sample = port.read(65536)
                        sink = first if triggered_at is None else second
                        sink.write(sample)
                        sink.flush()
                        if triggered_at is None:
                            stage1.extend(sample)
                            normalized = stage1.replace(b"\r\n", b"\n")
                            if all(marker in normalized for marker in (
                                b"online CPUs: 0\n", b"6.18 handoff ready: waiting for one host trigger",
                                b"TB371FC FDT END",
                            )):
                                port.write(b"TB371FC-LINUX618\n")
                                port.flush()
                                triggered_at = time.monotonic()
                                print("R108 accepted host trigger for Linux 6.18", flush=True)
                        else:
                            stage2.extend(sample)
                            if b"TB371FC-LINUX618-DIAG END" in stage2:
                                returned_port = port
                                port = None
                                return returned_port, bytes(stage2)
                            if time.monotonic() - triggered_at > 36 and b"6.18 handoff ready" in stage2:
                                # A fresh Stage-1 report after the handoff points to an early reset.
                                if b"TB371FC FDT END" in stage2:
                                    port.write(b"TB371FC-FASTBOOT\n")
                                    port.flush()
                                    print("Requested Fastboot from the restarted R108 carrier", flush=True)
                                    stage2.clear()
                    except (serial.SerialException, OSError):
                        if port is not None:
                            port.close()
                            port = None
                if time.monotonic() >= next_fastboot_check:
                    if runner.is_fastboot(device):
                        raise RuntimeError(f"Returned to Fastboot before the Stage-2 report: {fastboot_ready()}")
                    next_fastboot_check = time.monotonic() + 3
                if not selected:
                    time.sleep(0.2)
    finally:
        if port is not None:
            port.close()
    raise TimeoutError("No completed Linux 6.18 Stage-2 report over CDC")


def verify_baseline(port, report, output):
    report = report.replace(b"\r\n", b"\n").rsplit(b"\nTB371FC-LINUX618-DIAG\n", 1)[-1]
    if not re.search(rb"(?m)^online CPUs: 0-7$", report):
        raise RuntimeError("Stage-2 did not report eight online CPUs")
    if b"hardware watchdog armed" not in report:
        raise RuntimeError("Stage-2 did not report an active watchdog")
    for name in (b"sda", b"sdb", b"sdc", b"sdd", b"sde", b"sdf"):
        if not re.search(rb"(?m)^\s+\d+\s+\d+\s+\d+\s+" + name + rb"$", report):
            raise RuntimeError(f"Missing UFS LUN {name.decode()}")
    memory = receive_reply(port, "shell iomem", output / "iomem.log")
    if b"System RAM" not in memory:
        raise RuntimeError("Stage-2 did not report physical RAM mappings")
    reads = [receive_reply(port, "read-head boot_a", output / f"boot-head-{i}.log") for i in (1, 2)]
    digests = [re.search(runner.BLOCK_RESULT, reply) for reply in reads]
    if not all(digests) or digests[0][1] != digests[1][1]:
        raise RuntimeError("The two read-only boot_a head reads did not agree")
    print(f"Baseline PASS, 8 cores, 6 LUNs, watchdog and boot_a head {digests[0][1].decode()}", flush=True)


def test_display(port, output, manifest, modules):
    for path in modules:
        data, digest, release = uploader.identify(path, manifest)
        print(f"Loading {path.name} {len(data)} bytes, {release}, SHA-256 {digest}", flush=True)
        previous_timeout = port.timeout
        port.timeout = 0.025
        try:
            uploader.upload(port, path.name, data, digest, release, True)
        finally:
            port.timeout = previous_timeout
            receive_reply(port, "shell lsmod", output / f"{path.stem}-lsmod.log")
            receive_reply(port, "shell dmesg", output / f"{path.stem}-dmesg.log")
            receive_reply(port, "shell display", output / f"{path.stem}-display.log")
    for name, request in (
        ("pattern", "display pattern"),
        ("display-after-pattern", "shell display"),
        ("brightness-low", "display brightness low"),
        ("brightness-high", "display brightness high"),
        ("brightness-restore", "display brightness restore"),
        ("dmesg-final", "shell dmesg"),
    ):
        reply = receive_reply(port, request, output / f"{name}.log")
        if name == "pattern" and b"ERROR" in reply:
            time.sleep(1)
            reply = receive_reply(port, request, output / "pattern-retry.log")
        if b"ERROR" in reply and name in {"pattern", "brightness-low", "brightness-high", "brightness-restore"}:
            print(reply.decode("utf-8", "replace"), flush=True)
        if name in {"pattern", "brightness-low", "brightness-high"}:
            time.sleep(3)


def restore(output):
    runner.verify_image(BACKUP, BACKUP_SHA, True)
    if android_ready():
        invoke(ADB, "reboot", "bootloader")
    print(await_value(45, fastboot_ready), flush=True)
    print(runner.write_recovery(device, BACKUP, BACKUP_SHA), flush=True)
    print(invoke(FASTBOOT, "reboot"), flush=True)
    deadline = time.monotonic() + 120
    requested = False
    while time.monotonic() < deadline:
        if android_ready():
            readback = partitions_verified()
            (output / "restored-recovery.log").write_text(
                f"{SERIAL} {BUILD} slot _a boot_completed=1\n" + "\n".join(readback) + "\n",
                encoding="utf-8",
            )
            print(f"ColorOS started and the complete recovery_a SHA-256 is {BACKUP_SHA}", flush=True)
            return
        state = runner.run(ADB, SERIAL, "get-state", timeout=3)[1].strip()
        if state == "recovery" and not requested:
            invoke(ADB, "reboot")
            requested = True
        time.sleep(1)
    raise TimeoutError("Original recovery was written, but ColorOS return was not confirmed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("baseline", "display", "reflash-display", "restore"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--image", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--modules", nargs=2, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.mode == "restore":
        restore(args.output)
        return
    if args.mode in {"baseline", "reflash-display"}:
        assert args.image and args.sha256
        runner.verify_image(BACKUP, BACKUP_SHA, True)
        runner.verify_image(args.image, args.sha256)
    if args.mode == "baseline":
        if not android_ready():
            raise RuntimeError("Expected authenticated ColorOS ADB before the candidate write")
        readback = partitions_verified()
        print(f"ADB preflight {SERIAL} {BUILD} slot _a, {readback}", flush=True)
        invoke(ADB, "reboot", "bootloader")
    print(await_value(45, fastboot_ready), flush=True)
    if args.mode in {"baseline", "reflash-display"}:
        print(runner.write_recovery(device, args.image, args.sha256), flush=True)
    print(invoke(FASTBOOT, "reboot", "recovery"), flush=True)
    port, report = wait_for_stage2(args.output)
    with port:
        try:
            verify_baseline(port, report, args.output)
            if args.mode in {"display", "reflash-display"}:
                assert args.manifest and args.modules
                test_display(port, args.output, args.manifest, args.modules)
        finally:
            try:
                port.write(b"reboot bootloader\n")
                port.flush()
            except serial.SerialException as error:
                print(f"Could not send the Stage-2 Fastboot command: {error}", flush=True)
    print(await_value(60, fastboot_ready), flush=True)
    print("Verified Linux 6.18 CDC command return to Fastboot", flush=True)


if __name__ == "__main__":
    main()
