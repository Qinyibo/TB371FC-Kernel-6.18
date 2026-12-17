"""Start a read-only capture when the TB371FC diagnostic USB exposes authorized ADB."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import time


def adb_command(adb, serial, *args, **kwargs):
    return subprocess.run([adb, "-s", serial, *args], timeout=15, **kwargs)


def current_state(log):
    try:
        return json.loads(log.read_text(encoding="utf-8-sig").splitlines()[-1])
    except (OSError, IndexError, json.JSONDecodeError):
        return {}


def diagnostic_serial(adb, state):
    if not any("VID_1D6B&PID_0106" in item["InstanceId"] for item in state.get("usb", [])):
        return None
    candidates = [match[1] for row in state.get("adb", [])
                  if (match := re.match(r"^([A-Za-z0-9_.-]+)\s+device(?:\s|$)", row))]
    if len(candidates) != 1:
        return None
    try:
        result = adb_command(adb, candidates[0], "shell", "getprop ro.boot.hardware",
                             capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        return None
    return candidates[0] if result.returncode == 0 and result.stdout.strip() == "tb371fc" else None


def capture(adb, serial, output, active):
    print(f"{datetime.now(timezone.utc).isoformat()} Authenticated ADB on TB371FC", flush=True)
    with (output / "adb-logcat-live.txt").open("wb") as log:
        process = subprocess.Popen([adb, "-s", serial, "logcat", "-b", "all", "-v", "threadtime"],
                                   stdout=log, stderr=subprocess.STDOUT)
        try:
            with (output / "adb-startup-state.txt").open("wb") as status:
                for command in (
                    "uname -r; getprop ro.build.version.sdk; getenforce; cat /proc/uptime",
                    "for key in sys.boot_completed apexd.status init.svc.zygote init.svc.surfaceflinger; "
                    'do echo "$key=$(getprop "$key")"; done',
                    "mount; service list",
                    "dmesg",
                ):
                    try:
                        adb_command(adb, serial, "shell", command, stdout=status, stderr=subprocess.STDOUT)
                    except subprocess.TimeoutExpired:
                        status.write(f"Timed out: {command}\n".encode())
                        break
            while process.poll() is None and active():
                time.sleep(1)
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("usb_log", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--adb", required=True)
    args = parser.parse_args()
    deadline = time.monotonic() + 1200

    def active():
        return time.monotonic() < deadline and not (args.output / "returned-fastboot.json").exists()

    while active():
        serial = diagnostic_serial(args.adb, current_state(args.usb_log))
        if serial is not None:
            capture(args.adb, serial, args.output, active)
            return
        time.sleep(0.5)


if __name__ == "__main__":
    main()
