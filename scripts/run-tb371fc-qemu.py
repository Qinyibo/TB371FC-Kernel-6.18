#!/usr/bin/env python3
"""Boot a TB371FC diagnostic payload under board QEMU and capture serial output."""
import argparse
import json
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("qemu", type=Path)
parser.add_argument("inputs", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--generated-dtb", action="store_true",
                    help="Use the emulator-generated tree instead of inputs/board.dtb")
parser.add_argument("--append", default="")
parser.add_argument("--reference-power", action="store_true",
                    help="Enable the emulator RPMh reference and legacy PDC VERSION")
parser.add_argument("--reference-llcc-smem", action="store_true",
                    help="Enable emulator LLCC and SMEM references with unlocked mutexes")
parser.add_argument("--debug-mmio", action="store_true")
parser.add_argument("--global-property", action="append", default=[])
parser.add_argument("--timeout", type=int, default=80)
args = parser.parse_args()
if args.timeout <= 0:
    parser.error("--timeout must be positive")
for name in ("Image", "initramfs.cpio.gz") + (() if args.generated_dtb else ("board.dtb",)):
    if not (args.inputs / name).is_file():
        parser.error(f"Missing guest input: {args.inputs / name}")
args.output.mkdir()
cmdline = (
    "earlycon=qcom_geni,0xa90000 console=ttyMSM0,115200n8 keep_bootcon "
    "rdinit=/init loglevel=8 ignore_loglevel initcall_debug panic=-1 "
    "efi=noruntime video=efifb:off"
)
command = [
    str(args.qemu.resolve()), "-M", "tb371fc,spmi-profile=reference,kernel-load-base=0xa4000000",
    "-accel", "tcg,thread=multi", "-m", "1G", "-smp", "8", "-display", "none",
    "-monitor", "none", "-serial", "stdio", "-no-reboot", "-kernel",
    str(args.inputs / "Image"), "-initrd", str(args.inputs / "initramfs.cpio.gz"),
    "-append", (cmdline + " " + args.append).strip(),
]
if args.reference_power:
    command[2] += ",rpmh-profile=reference"
    command += ["-global", "qcom-pdc.reference-version=0x20000"]
if args.reference_llcc_smem:
    command[2] += ",smem-profile=reference-empty"
    command += [
        "-global", "qcom-sm8250-llcc.enabled-reference=on",
        "-global", "qcom-tcsr-mutex.boot-unlocked-reference=on",
    ]
for prop in args.global_property:
    command += ["-global", prop]
if args.debug_mmio:
    command += ["-d", "unimp,guest_errors"]
if not args.generated_dtb:
    command += ["-dtb", str(args.inputs / "board.dtb")]
(args.output / "command.json").write_text(json.dumps(command, indent=2) + "\n")
with (args.output / "serial.log").open("wb") as serial, (args.output / "qemu.log").open("wb") as stderr:
    try:
        result = subprocess.run(command, stdout=serial, stderr=stderr, timeout=args.timeout)
        reason = {"exit_code": result.returncode}
    except subprocess.TimeoutExpired:
        reason = {"timed_out": args.timeout}
log = (args.output / "serial.log").read_bytes()
reason.update({
    "entered_initramfs": b"TB371FC-LINUX618-DIAG: entered initramfs" in log,
    "kernel_panic": b"Kernel panic - not syncing" in log,
})
(args.output / "result.json").write_text(json.dumps(reason, indent=2) + "\n")
