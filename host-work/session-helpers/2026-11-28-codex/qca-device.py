"""Record TB371FC WLAN PCIe enumeration over the read-only CDC probe."""

import argparse
import base64
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import struct
import sys
import time

spec = spec_from_file_location("gpu_device", Path(__file__).with_name("gpu-device.py"))
sys.modules[spec.name] = module_from_spec(spec)
spec.loader.exec_module(sys.modules[spec.name])

from gpu_device import (
    BACKUP, BACKUP_SHA, await_value, boot_stage2, check_baseline, device,
    fastboot_ready, receive_reply, restore, runner, upload_modules,
)
from tianma_device import test_display


INPUT_EVENT = struct.Struct("<qqHHi")
EV_ABS = 3
ABS_MT_POSITION_X = 53
ABS_MT_POSITION_Y = 54
ABS_MT_TRACKING_ID = 57
TOUCH_EVENT_REPLY = re.compile(
    rb"(?m)^TB371FC TOUCH EVENTS (\d+)\r?\n([A-Za-z0-9+/=\r\n]*?)"
    rb"^TB371FC TOUCH EVENTS END\r?$"
)


def capture_touch(port, output, seconds):
    status = receive_reply(port, "touch status", output / "touch-status.log")
    if b"Novatek input ready:" not in status or b"TB371FC OK touch" not in status:
        raise RuntimeError("The Novatek SPI input node did not register")
    print(status.decode("utf-8", "replace"), flush=True)
    if not seconds:
        return
    reply = receive_reply(port, "display brightness low", output / "visible-low.log")
    if b"TB371FC OK display" not in reply:
        raise RuntimeError("Could not set low brightness for the visual check")
    print("DISPLAY_READY: color bars at low brightness. Brightness rises in 18 seconds.", flush=True)
    try:
        time.sleep(18)
        reply = receive_reply(port, "display brightness high", output / "visible-high.log")
        if b"TB371FC OK display" not in reply:
            raise RuntimeError("Could not set high brightness for the visual check")
        print("DISPLAY_HIGH: now at high brightness.", flush=True)
        time.sleep(18)
    finally:
        receive_reply(port, "display brightness restore", output / "visible-restore.log")
    deadline = time.monotonic() + seconds
    print("TOUCH_READY: Tianma color bars on. Tap and swipe across both halves.", flush=True)
    events = []
    for attempt in range(1, (seconds + 11) // 12 + 1):
        if time.monotonic() >= deadline:
            break
        reply = receive_reply(port, "touch sample", output / f"touch-{attempt}.log", timeout=20)
        sample = TOUCH_EVENT_REPLY.search(reply)
        if sample is None or b"TB371FC OK touch" not in reply:
            raise RuntimeError("Invalid evdev capture reply")
        payload = base64.b64decode(b"".join(sample[2].split()), validate=True)
        if len(payload) != int(sample[1]) * INPUT_EVENT.size:
            raise RuntimeError("Touch count and sample size differ")
        events.extend(INPUT_EVENT.iter_unpack(payload))
        coordinates = {code for _, _, kind, code, _ in events if kind == EV_ABS}
        contacts = sum(kind == EV_ABS and code == ABS_MT_TRACKING_ID and value >= 0
                       for _, _, kind, code, value in events)
        if {ABS_MT_POSITION_X, ABS_MT_POSITION_Y} <= coordinates and contacts:
            print(f"Captured {len(events)} evdev events with {contacts} contacts and X/Y coordinates", flush=True)
            (output / "touch-events.json").write_text(json.dumps(events, indent=2) + "\n", encoding="utf-8")
            return
    if events:
        (output / "touch-events-partial.json").write_text(json.dumps(events, indent=2) + "\n", encoding="utf-8")
    print("Touch event verification awaits a physical sample.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("output", type=Path)
    parser.add_argument("--wlan", action="store_true")
    parser.add_argument("--scan", action="store_true")
    parser.add_argument("--display-gpu", action="store_true", help="also check Tianma and Adreno in the same boot")
    parser.add_argument("--touch", action="store_true", help="check the Tianma Novatek input node")
    parser.add_argument("--touch-seconds", type=int, default=0, help="window for optional physical touch samples")
    parser.add_argument("--reuse", action="store_true", help="boot the candidate from the preceding verified flash")
    args = parser.parse_args()
    if args.scan and not args.wlan:
        parser.error("--scan requires --wlan")
    if (args.touch and not args.display_gpu) or (args.touch_seconds and not args.touch):
        parser.error("enable --display-gpu for --touch and --touch for --touch-seconds")
    if not 0 <= args.touch_seconds <= 120:
        parser.error("--touch-seconds must be between 0 and 120")
    reference = args.image.parent.parent / "tb371fc-m2-tianma/display-r5/iomem.log"
    runner.verify_image(BACKUP, BACKUP_SHA, exact_size=True)
    runner.verify_image(args.image, args.sha256)
    state = await_value(15, fastboot_ready)
    print(f"{state}\nBackup: {BACKUP.stat().st_size} bytes {BACKUP_SHA}\n"
          f"Candidate: {args.image.stat().st_size} bytes {args.sha256}", flush=True)
    if args.reuse:
        print("Booting the candidate already written to recovery_a", flush=True)
    else:
        print(runner.write_recovery(device, args.image, args.sha256), flush=True)
    baseline_passed = False
    try:
        port, report = boot_stage2(args.output)
        with port:
            try:
                check_baseline(port, report, args.output, reference)
                baseline_passed = True
                if args.display_gpu:
                    directory = args.image.parent
                    display = args.output / "display"
                    display.mkdir()
                    test_display(port, display, directory / "modules.sha256", (
                        directory / "tb371fc-ktz8866.ko",
                        directory / "panel-novatek-nt36523.ko",
                    ))
                    for name in ("brightness-low", "brightness-high", "brightness-restore"):
                        if b"TB371FC OK display" not in (display / f"{name}.log").read_bytes():
                            raise RuntimeError(f"Display check failed: {name}")
                    pattern_log = display / "pattern-retry.log"
                    if not pattern_log.exists():
                        pattern_log = display / "pattern.log"
                    if b"Wrote and read back 2944x1840" not in pattern_log.read_bytes():
                        raise RuntimeError("The Tianma framebuffer did not read back correctly")
                if args.touch:
                    upload_modules(port, args.image.parent, ("nt36523_ts.ko",))
                    capture_touch(port, args.output, args.touch_seconds)
                upload_modules(port, args.image.parent, ("pci-pwrctrl-pwrseq.ko",))
                for attempt in range(4):
                    reply = receive_reply(port, "pcie status", args.output / f"pcie-{attempt}.log")
                    print(reply.decode("utf-8", "replace"), flush=True)
                    if b"TB371FC OK pcie" in reply:
                        break
                    time.sleep(3)
                else:
                    raise RuntimeError("The QCA6390 PCIe endpoint did not enumerate")
                if args.wlan:
                    reply = receive_reply(port, "wlan start", args.output / "wlan-start.log", timeout=75)
                    print(reply.decode("utf-8", "replace"), flush=True)
                    if b"TB371FC OK wlan" not in reply:
                        raise RuntimeError("Loading the ath11k module stack failed")
                    for attempt in range(6):
                        reply = receive_reply(port, "wlan status", args.output / f"wlan-{attempt}.log")
                        print(reply.decode("utf-8", "replace"), flush=True)
                        if (args.scan and b"wiphy=phy" in reply) or (
                            not args.scan and b"chip_id " in reply and b"board_id " in reply
                        ):
                            break
                        time.sleep(3)
                    else:
                        raise RuntimeError("The requested WLAN initialization milestone was not seen")
                    if args.scan:
                        reply = receive_reply(port, "wlan scan", args.output / "scan.log", timeout=40)
                        print(reply.decode("utf-8", "replace"), flush=True)
                        if b"WLAN scan exit=0" not in reply or b"TB371FC OK wlan" not in reply:
                            raise RuntimeError("Wi-Fi scan failed")
                if args.display_gpu:
                    result = receive_reply(port, "gpu render", args.output / "render.log", timeout=55)
                    print(result.decode("utf-8", "replace"), flush=True)
                    if b"PASS Adreno 650 GLES" not in result or b"GLES process exit=0" not in result:
                        raise RuntimeError("Adreno GLES hardware pixel verification failed")
            finally:
                try:
                    receive_reply(port, "shell dmesg", args.output / "dmesg.log")
                finally:
                    port.write(b"reboot bootloader\n")
                    port.flush()
    finally:
        print(f"WLAN trial returned to Fastboot: {await_value(130, fastboot_ready)}", flush=True)
        if not baseline_passed:
            restore(args.output)


if __name__ == "__main__":
    main()
