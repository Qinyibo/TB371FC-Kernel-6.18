"""Flash W11-DEVFREQ to boot_a (single variable, rollback W10-FINAL 4995f8c0)."""
import hashlib, re, subprocess, sys, time
from pathlib import Path

ADB = r"<ANDROID_SDK>\platform-tools\adb.exe"
FB = r"<ANDROID_SDK>\platform-tools\fastboot.exe"
SER = "<DEVICE_SERIAL>"
IMG = Path(r"<PROJECT_ROOT>\live-1221-01a2965a-w08\boot-W11-DEVFREQ-d0c482d6.img")
EXP_SIZE = 31674368
EXP_SHA = "d0c482d6e8c4da89b9bd97ec3e44f2b38fc5b4ed7504bc4246329b696e45e952"
EXP_BID = "bb4d1fbabd47f62a9c04bfd877e2a5ad49af79e1"
EXP_V = "8c7bf6592add61262bafcd8e474d4eff9d79f57bc932668ccb241331c3c8b3c3"
EXP_S = "79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd"

def run(args, timeout=60):
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).strip()

def adb_su(cmd, timeout=60):
    rc, out = run([ADB, "-s", SER, "shell", "su", "0", "sh", "-c", cmd], timeout)
    if rc != 0:
        raise RuntimeError(f"adb_su failed ({rc}): {cmd}\n{out}")
    return out

assert IMG.stat().st_size == EXP_SIZE
assert hashlib.sha256(IMG.read_bytes()).hexdigest() == EXP_SHA

print("STEP 1: Confirm pre-flash W10-FINAL identity", flush=True)
pre = adb_su("uname -v; cat /sys/class/devfreq/3d00000.gpu/polling_interval; getprop ro.boot.slot_suffix")
print(pre, flush=True)
assert "_a" in pre

print("STEP 2: Reboot to bootloader", flush=True)
run([ADB, "-s", SER, "reboot", "bootloader"], 20)
fb_ok = False
for _ in range(90):
    rc, out = run([FB, "devices"], 10)
    if SER in out:
        fb_ok = True
        break
    time.sleep(0.5)
assert fb_ok, "fastboot device did not appear"

rc, cur_slot = run([FB, "-s", SER, "getvar", "current-slot"], 10)
assert "current-slot: a" in cur_slot, cur_slot
print("STEP 3: Flash boot_a W11-DEVFREQ", flush=True)
rc, fout = run([FB, "-s", SER, "flash", "boot_a", str(IMG)], 80)
print(fout, flush=True)
assert rc == 0 and "Sending 'boot_a'" in fout and "Writing 'boot_a'" in fout and "Finished. Total time:" in fout
rc, _ = run([FB, "-s", SER, "reboot"], 15)
assert rc == 0

print("STEP 4: Wait for Android boot_completed", flush=True)
t0 = time.monotonic()
booted = False
while time.monotonic() - t0 < 120:
    rc, out = run([ADB, "-s", SER, "shell", "getprop sys.boot_completed"], 10)
    if rc == 0 and out.strip() == "1":
        booted = True
        break
    time.sleep(1.0)
assert booted, "W11-DEVFREQ did not reach boot_completed within 120s"
print(f"BOOTED in {time.monotonic()-t0:.1f}s", flush=True)
time.sleep(3)

print("STEP 5: Verify readback, Build ID, polling_interval=20, and health", flush=True)
info = adb_su(f"""
set -eu
uname -a
echo "BID=$(od -An -tx1 -j16 /sys/kernel/notes 2>/dev/null | tr -d ' \\n')"
echo "POLL=$(cat /sys/class/devfreq/3d00000.gpu/polling_interval)"
echo "GOV=$(cat /sys/class/devfreq/3d00000.gpu/governor)"
echo "CPU_GOV=$(cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor)/$(cat /sys/devices/system/cpu/cpufreq/policy4/scaling_governor)/$(cat /sys/devices/system/cpu/cpufreq/policy7/scaling_governor)"
echo "PPS=$(cat /sys/module/tb371fc_smb1396_pps/parameters/enable)"
echo "VOL=$(cmd media_session volume --stream 3 --get 2>/dev/null | grep -oE 'volume is [0-9]+')"
echo "BOOT_SHA=$(dd if=/dev/block/by-name/boot_a bs=4096 count={EXP_SIZE//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "VENDOR_SHA=$(dd if=/dev/block/by-name/vendor_a bs=4096 count=27282 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "SYSTEM_SHA=$(dd if=/dev/block/by-name/system_a bs=4096 count=324549 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "MDSS_HALT=$(dmesg | grep -E 'halted firmware scanout|legacy_scanout' | head -n 4)"
echo "SVCS=$(service list | wc -l)"
""", 90)
print(info, flush=True)
assert f"BOOT_SHA={EXP_SHA}" in info
assert f"VENDOR_SHA={EXP_V}" in info
assert f"SYSTEM_SHA={EXP_S}" in info
assert "POLL=20" in info
assert "PPS=N" in info
assert "CPU_GOV=schedutil/schedutil/schedutil" in info
print("W11_DEVFREQ_FLASH_AND_VERIFY_PASS", flush=True)
