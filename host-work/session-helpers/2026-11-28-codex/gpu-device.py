"""Check the TB371FC GPU candidate through the verified recovery-only path."""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re
import sys
import traceback

spec = spec_from_file_location("tianma_device", Path(__file__).with_name("tianma-device.py"))
sys.modules[spec.name] = module_from_spec(spec)
spec.loader.exec_module(sys.modules[spec.name])

from tianma_device import (
    BACKUP, BACKUP_SHA, FASTBOOT, await_value, device, fastboot_ready, invoke,
    receive_reply, restore, runner, uploader, verify_baseline, wait_for_stage2,
)


def boot_stage2(output):
    output.mkdir(parents=True)
    print(invoke(FASTBOOT, "reboot", "recovery"), flush=True)
    return wait_for_stage2(output)


def check_baseline(port, report, output, reference):
    verify_baseline(port, report, output)
    pattern = rb"(?m)^([0-9a-f]+)-([0-9a-f]+) : System RAM\r?$"
    actual = re.findall(pattern, (output / "iomem.log").read_bytes())
    expected = re.findall(pattern, reference.read_bytes())
    if not actual or actual != expected:
        raise RuntimeError(f"Live System RAM banks differ from Tianma R5: {actual!r}")
    total = sum(int(end, 16) - int(start, 16) + 1 for start, end in actual)
    print(f"Live RAM map matches Tianma R5 ({total} bytes)", flush=True)


def upload_modules(port, directory, names):
    manifest = directory / "modules.sha256"
    for name in names:
        data, digest, release = uploader.identify(directory / name, manifest)
        print(f"Loading {name} {release} SHA-256 {digest}", flush=True)
        previous_timeout = port.timeout
        port.timeout = 0.025
        try:
            uploader.upload(port, name, data, digest, release, True)
        finally:
            port.timeout = previous_timeout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("output", type=Path)
    parser.add_argument("--probe-only", action="store_true")
    args = parser.parse_args()
    runner.verify_image(BACKUP, BACKUP_SHA, exact_size=True)
    runner.verify_image(args.image, args.sha256)
    reference = args.image.parent.parent / "tb371fc-m2-tianma/display-r5/iomem.log"
    if not reference.is_file():
        raise FileNotFoundError(reference)
    args.output.mkdir(parents=True)
    preflight = await_value(15, fastboot_ready)
    metadata = f"{preflight}\nBackup: {BACKUP.stat().st_size} bytes {BACKUP_SHA}\n"
    metadata += f"Candidate: {args.image.stat().st_size} bytes {args.sha256}\n"
    print(metadata, flush=True)
    (args.output / "preflight.log").write_text(metadata, encoding="utf-8")
    write_log = runner.write_recovery(device, args.image, args.sha256)
    (args.output / "flash.log").write_text(write_log, encoding="utf-8")
    print(write_log, flush=True)

    baseline_passed = False
    try:
        baseline = args.output / "baseline"
        port, report = boot_stage2(baseline)
        with port:
            check_baseline(port, report, baseline, reference)
            port.write(b"reboot bootloader\n")
            port.flush()
        print(f"Baseline returned to Fastboot: {await_value(60, fastboot_ready)}", flush=True)
        baseline_passed = True

        gpu = args.output / "gpu"
        port, report = boot_stage2(gpu)
        with port:
            try:
                check_baseline(port, report, gpu, reference)
                upload_modules(port, args.image.parent, ("tb371fc-ktz8866.ko", "panel-novatek-nt36523.ko"))
                receive_reply(port, "shell lsmod", gpu / "modules.log")
                probe = receive_reply(port, "gpu probe", gpu / "probe.log", timeout=40)
                print(probe.decode("utf-8", "replace"), flush=True)
                if not args.probe_only:
                    result = receive_reply(port, "gpu render", gpu / "render.log", timeout=55)
                    print(result.decode("utf-8", "replace"), flush=True)
                    if not all(marker in result for marker in (
                        b"DRM driver=msm", b"GL_RENDERER=", b"PASS Adreno 650 GLES",
                        b"GLES process exit=0", b"TB371FC OK gpu",
                    )):
                        raise RuntimeError("Adreno GLES hardware pixel verification failed")
                if b"TB371FC OK gpu" not in probe:
                    raise RuntimeError("Adreno kernel probe failed")
            finally:
                try:
                    receive_reply(port, "shell dmesg", gpu / "dmesg.log")
                finally:
                    port.write(b"reboot bootloader\n")
                    port.flush()
        print(f"GPU run returned to Fastboot: {await_value(60, fastboot_ready)}", flush=True)
    except Exception:
        (args.output / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
        try:
            state = await_value(135, fastboot_ready)
        except TimeoutError:
            if not baseline_passed:
                restore(args.output)
            raise
        print(f"Fastboot after failed trial: {state}", flush=True)
        if not baseline_passed:
            restore(args.output)
        raise


if __name__ == "__main__":
    main()
