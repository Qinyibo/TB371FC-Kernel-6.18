"""Hold the Tianma test pattern at one brightness on the verified tablet."""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import time

helpers = Path(__file__).resolve().parent
spec = spec_from_file_location("gpu_device", helpers / "gpu-device.py")
sys.modules[spec.name] = module_from_spec(spec)
spec.loader.exec_module(sys.modules[spec.name])

from gpu_device import (
    BACKUP, BACKUP_SHA, await_value, boot_stage2, check_baseline,
    fastboot_ready, receive_reply, runner, upload_modules,
)

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("candidate", type=Path, help="image already verified and written to recovery_a")
parser.add_argument("destination", type=Path, help="new run directory")
parser.add_argument("sha256", help="expected hash of the image already written")
args = parser.parse_args()
candidate = args.candidate
destination = args.destination
digest = args.sha256
runner.verify_image(BACKUP, BACKUP_SHA, exact_size=True)
runner.verify_image(candidate, digest)
print(await_value(15, fastboot_ready), flush=True)
reference = candidate.parent.parent / "tb371fc-m2-tianma/display-r5/iomem.log"
try:
    port, report = boot_stage2(destination)
    with port:
        try:
            check_baseline(port, report, destination, reference)
            upload_modules(port, candidate.parent, ("tb371fc-ktz8866.ko", "panel-novatek-nt36523.ko"))
            for attempt in range(2):
                pattern = receive_reply(port, "display pattern", destination / f"pattern-{attempt}.log")
                if b"Wrote and read back 2944x1840" in pattern:
                    break
                time.sleep(1)
            else:
                raise RuntimeError("The Tianma test pattern did not read back")
            reply = receive_reply(port, "display brightness low", destination / "brightness-fixed.log")
            if b"actual=511" not in reply or b"TB371FC OK display" not in reply:
                raise RuntimeError("The requested fixed brightness did not take effect")
            print("FIXED_READY: two halves should show color bars. Brightness stays at 511 for 50 seconds.", flush=True)
            for index in range(3):
                if index:
                    time.sleep(25)
                receive_reply(port, "shell display", destination / f"display-fixed-{index}.log")
            print("FIXED_DONE: restoring the original brightness.", flush=True)
        finally:
            try:
                receive_reply(port, "display brightness restore", destination / "brightness-restore.log")
            finally:
                port.write(b"reboot bootloader\n")
                port.flush()
finally:
    print(f"Returned to Fastboot: {await_value(130, fastboot_ready)}", flush=True)
