#!/usr/bin/env python3
"""Check the live AOSP Perfetto data path without writing a trace on device."""
import base64
from pathlib import Path
import re
import subprocess
import sys

adb, serial, source, destination = sys.argv[1:]
output = Path(destination).resolve()
output.mkdir()
source = Path(source).resolve()


def shell(cmd, payload=b""):
    return subprocess.run(
        [adb, "-s", serial, "shell", "-T", cmd], input=payload,
        stdout=subprocess.PIPE, timeout=15, check=True,
    ).stdout


def identity():
    info = shell("set -e; cat /proc/sys/kernel/random/boot_id; "
                 "getprop init.svc.traced; pidof traced; pidof traced_probes")
    boot, state, pid, probes = info.decode().split()
    if state != "running":
        sys.exit("traced: " + state)
    return boot, int(pid), int(probes)


start = identity()
print("boot, traced, traced_probes:", *start)
query = shell("perfetto --query").decode()
for name in ("linux.ftrace", "linux.sys_stats"):
    if name not in query.split():
        sys.exit("missing data source: " + name)
    print("source:", name)

config = b"""
buffers { size_kb: 512 }
data_sources { config {
    name: "linux.sys_stats"
    sys_stats_config { stat_period_ms: 200 stat_counters: STAT_CPU_TIMES }
} }
duration_ms: 2500
"""
# adb.exe converts LF on stdout, so keep the binary stream on the device side.
encoded = shell("set -o pipefail; perfetto --txt -c - -o - | base64", config)
trace = base64.b64decode(b"".join(encoded.splitlines()), validate=True)
(output / "cpu.pftrace").write_bytes(trace)
decoded = subprocess.run(
    ["aprotoc", "-I.", "--decode=perfetto.protos.Trace",
     "protos/perfetto/trace/trace.proto"],
    cwd=source, input=trace, stdout=subprocess.PIPE, check=True,
).stdout.decode()
samples = {cpu: [] for cpu in range(8)}
for entry in re.findall(r"cpu_stat \{([^{}]*)\}", decoded):
    values = {k: int(v) for k, v in re.findall(r"(\w+): (\d+)", entry)}
    samples[values["cpu_id"]].append(sum(values[key] for key in (
        "user_ns", "system_mode_ns", "idle_ns")))
for cpu, counters in samples.items():
    if len(counters) < 2 or counters[-1] <= counters[0]:
        sys.exit(f"no CPU time progress on CPU {cpu}: {counters}")
    print(f"cpu={cpu} samples={len(counters)} delta_ns={counters[-1]-counters[0]}")
if identity() != start:
    sys.exit("producer or service restarted")
