"""10/10 unattended ACK->ACK reboot check on W11-DEVFREQ + V21-MESA2633-ADPF2."""
import json, re, subprocess, time
from pathlib import Path

ADB = r"<ANDROID_SDK>\platform-tools\adb.exe"
SER = "<DEVICE_SERIAL>"
OUT = Path(r"<PROJECT_ROOT>\live-1221-01a2965a-w08\v21-final\w11-v21-10boot.json")

def run(args, timeout=30):
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).strip()

def su(cmd, timeout=30):
    p = subprocess.run([ADB, "-s", SER, "shell", "su 0 sh"],
                       input=cmd.replace("\r\n", "\n"), text=True,
                       capture_output=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"su failed: {p.stdout}\n{p.stderr}")
    return p.stdout.strip()

rows = []
for i in range(1, 11):
    t0 = time.monotonic()
    print(f"[{i}/10] adb reboot...", flush=True)
    run([ADB, "-s", SER, "reboot"], 20)
    time.sleep(8)
    ok = False
    while time.monotonic() - t0 < 120:
        rc, out = run([ADB, "-s", SER, "shell", "getprop sys.boot_completed"], 8)
        if rc == 0 and out.strip() == "1":
            ok = True
            break
        time.sleep(1.0)
    dt = round(time.monotonic() - t0, 1)
    assert ok, f"reboot {i}/10 timed out >120s!"
    time.sleep(2.5)
    info = su("""
echo "UP=$(cut -d' ' -f1 /proc/uptime)"
echo "POLL=$(cat /sys/class/devfreq/3d00000.gpu/polling_interval)"
echo "LS=$(cat /dev/cpuctl/top-app/cpu.uclamp.latency_sensitive)"
echo "MDSS=$(dmesg | grep -m1 'halted firmware scanout')"
echo "CTL_FAIL=$(dmesg | grep -cE 'ctl_fail=0x[1-9]' || true)"
echo "SESS=$(dumpsys performance_hint | grep -c 'PID:' || true)"
echo "PPS=$(cat /sys/module/tb371fc_smb1396_pps/parameters/enable)"
echo "SVCS=$(service list | wc -l)"
echo "ERRS=$(logcat -d | grep -ciE 'TB371FC-Power|TB371FC-ADPF|Native format mismatch' || true)"
""", 30)
    kv = dict(line.split("=", 1) for line in info.splitlines() if "=" in line)
    assert kv["POLL"] == "20" and kv["LS"] == "1" and kv["CTL_FAIL"] == "0" and kv["PPS"] == "N" and kv["ERRS"] == "0", kv
    assert int(kv["SESS"]) >= 1, f"missing Active Session on boot {i}: {kv}"
    row = {"run": i, "dt_s": dt, **kv}
    rows.append(row)
    print(f"  PASS run={i} dt={dt}s up={kv['UP']}s poll={kv['POLL']} ls={kv['LS']} sess={kv['SESS']} svcs={kv['SVCS']} ctl_fail={kv['CTL_FAIL']} errs={kv['ERRS']}", flush=True)

OUT.write_text(json.dumps(rows, indent=2), encoding="utf-8")
dts = [r["dt_s"] for r in rows]
print(f"ALL_10_OF_10_PASS dt=[{min(dts)}, {max(dts)}]s saved={OUT}", flush=True)
