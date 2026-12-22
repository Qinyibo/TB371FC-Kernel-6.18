import hashlib, subprocess, sys, time
from pathlib import Path

ADB = r"<HOST_HOME>\Downloads\OPPOFirmwareTool-Windows-x64\tools\adb.exe"
FB = r"<ANDROID_SDK>\platform-tools\fastboot.exe"
SER = "<DEVICE_SERIAL>"
VPATH = "/dev/block/mapper/vendor_a"
SPATH = "/dev/block/mapper/system_a"
BPATH = "/dev/block/by-name/boot_a"

IMG = Path(r"<PROJECT_ROOT>\live-1221-01a2965a-w08\v23-hall\vendor-V23-HALL-cd29371b.img")
EXP_V_SHA = "cd29371b0dea6fbef621b1942a8a0d37c4f58f60db5028a4427e6a1cf9d6546d"
OLD_V_SIZE = 111783936
OLD_V_SHA = "3176091dbd6707a0bff7e2db24dfef08eae76488c67638612a67232371d186e1"
EXP_B_SIZE = 31690752
EXP_B_SHA = "8227dc495c8965b80c679e15d92df3ce64d8982191ac310337a110b16352c688"
EXP_S_SIZE = 1329352704
EXP_S_SHA = "79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd"
EXP_MH_SHA = "453b2e576928b0904798aaf3c4d18c6e8e9b1d48970b53ca17a566606aef0ce8"

def run(args, timeout=120):
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).strip()

def sh(script, timeout=120, su=False):
    cmd = [ADB, "-s", SER, "shell", "su 0 sh" if su else "sh"]
    p = subprocess.run(cmd, input=script.replace("\r\n", "\n"), text=True,
                       capture_output=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"shell rc={p.returncode}: {p.stdout}\n{p.stderr}")
    return (p.stdout + p.stderr).strip()

def wait_boot(label):
    t0 = time.monotonic()
    while time.monotonic() - t0 < 120:
        rc, out = run([ADB, "-s", SER, "shell", "getprop sys.boot_completed"], 10)
        if rc == 0 and out.strip() == "1":
            dt = time.monotonic() - t0
            print(f"{label}_BOOTED in {dt:.1f}s", flush=True)
            time.sleep(5)
            return dt
        time.sleep(1.0)
    raise RuntimeError(f"{label}: boot_completed timeout")

def verify_pass(label, v_size):
    out = sh(f"""
set -u
echo "BOOT_SHA=$(dd if={BPATH} bs=4096 count={EXP_B_SIZE//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "VENDOR_SHA=$(dd if={VPATH} bs=4096 count={v_size//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "SYSTEM_SHA=$(dd if={SPATH} bs=4096 count={EXP_S_SIZE//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "MH_SHA=$(sha256sum /vendor/bin/hw/android.hardware.sensors-service.multihal | awk '{{print $1}}')"
echo "SLOT=$(bootctl get-current-slot)/$(bootctl is-slot-marked-successful 0)"
echo "SVCS=$(service list | wc -l)"
echo "SENSORS_PID=$(pidof android.hardware.sensors-service.multihal || echo NONE)"
echo "POWER_PID=$(pidof android.hardware.power-service.tb371fc || echo NONE)"
echo "PPS=$(cat /sys/module/tb371fc_smb1396_pps/parameters/enable)"
echo "POLL=$(cat /sys/class/devfreq/3d00000.gpu/polling_interval)"
echo "LS=$(cat /dev/cpuctl/top-app/cpu.uclamp.latency_sensitive)"
echo "VOL=$(cmd media_session volume --stream 3 --get 2>/dev/null | grep -oE 'volume is [0-9]+')"
echo "IDMAP=$(cmd overlay dump | grep -A3 'TB371FCFramework' | grep -oE 'STATE_[A-Z]+' | head -n1 || echo NONE)"
echo "JDSP=$(dumpsys media.audio_flinger 2>/dev/null | grep -c 'James' || true)"
echo "HDR=$(dumpsys SurfaceFlinger 2>/dev/null | grep -E 'hdr10plus=' | head -n1 || true)"
echo "SEPOLICY_RULE=$(grep -c 'hal_sensors_default uhid_device_202704' /vendor/etc/selinux/vendor_sepolicy.cil || true)"
echo "AVC_HALL=$(dmesg | grep -iE 'avc:.*hal_sensors_default.*uhid' | wc -l)"
echo "HALL_INPUT=$(awk '/TB371FC Hall Lid Switch/{{f=1}} f{{print; if(/^$/) exit}}' /proc/bus/input/devices)"
echo "LID_STATE=$(dumpsys window | grep -E 'mLidState=|getLidBehavior=' | tr '\\n' ' ')"
echo "HALL_LOG=$(logcat -d | grep 'tb371fc hall' | tail -n 10)"
echo "SENSORS_COUNT=$(dumpsys sensorservice | awk '/^0x[0-9a-f]+\\)/{{c++}} END{{print c}}')"
echo "TOMBSTONES=$(ls -lt /data/tombstones/ 2>/dev/null | head -n 3)"
echo "SENSOR_ERRS=$(logcat -d | grep -iE 'SensorsMultiHal.*(fail|err)|FATAL.*sensors|tombstone.*sensors' | grep -v 'tb371fc hall' | head -n 10)"
""", timeout=120, su=True)
    print(f"=== {label} ===\n{out}", flush=True)
    assert f"BOOT_SHA={EXP_B_SHA}" in out
    assert f"VENDOR_SHA={EXP_V_SHA}" in out
    assert f"SYSTEM_SHA={EXP_S_SHA}" in out
    assert f"MH_SHA={EXP_MH_SHA}" in out
    assert "SLOT=0/1" in out
    assert "SENSORS_PID=NONE" not in out
    assert "POWER_PID=NONE" not in out
    assert "PPS=N" in out
    assert "POLL=20" in out
    assert "LS=1" in out
    assert "SEPOLICY_RULE=1" in out
    assert "TB371FC Hall Lid Switch" in out
    assert "LID_ABSENT" not in out
    assert "AVC_HALL=0" in out
    assert "hdr10plus=true" in out

def main():
    v_size = IMG.stat().st_size
    assert v_size % 4096 == 0 and v_size <= 580661248
    assert hashlib.sha256(IMG.read_bytes()).hexdigest() == EXP_V_SHA

    pre = sh(f"""
set -eu
echo "OLD_V=$(dd if={VPATH} bs=4096 count={OLD_V_SIZE//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "BOOT_SHA=$(dd if={BPATH} bs=4096 count={EXP_B_SIZE//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "SLOT=$(bootctl get-current-slot)/$(bootctl is-slot-marked-successful 0)"
echo "BAT=$(cat /sys/class/power_supply/qcom-battery/capacity 2>/dev/null || cat /sys/class/power_supply/battery/capacity 2>/dev/null || echo NA)"
""", timeout=90, su=True)
    print("PRECHECK:\n" + pre, flush=True)
    assert f"OLD_V={OLD_V_SHA}" in pre
    assert f"BOOT_SHA={EXP_B_SHA}" in pre
    assert "SLOT=0/1" in pre

    print("REBOOT -> recovery (TWRP)", flush=True)
    run([ADB, "-s", SER, "reboot", "recovery"], 20)
    tw_ok = False
    hopped = False
    for _ in range(110):
        rc, st = run([ADB, "-s", SER, "get-state"], 10)
        if rc == 0 and st.strip() == "recovery":
            tw_ok = True
            break
        if not hopped and Path(FB).exists():
            _, fbd = run([FB, "devices"], 5)
            if SER in fbd:
                hopped = True
                run([FB, "-s", SER, "reboot", "recovery"], 20)
        time.sleep(0.8)
    assert tw_ok, "TWRP timeout"
    time.sleep(2)

    chk = sh(f"""
set -eu
echo "IDENT=$(getprop ro.product.device)/$(getprop ro.boot.slot_suffix)"
echo "VRO=$(blockdev --getro {VPATH})"
echo "VSIZE=$(blockdev --getsize64 {VPATH})"
DM=$(readlink -f {VPATH} | xargs basename)
echo "NAME=$(cat /sys/block/$DM/dm/name) HOLDERS=$(ls -A /sys/block/$DM/holders || true)"
mount | grep -E ' /vendor ' && echo "VENDOR_MOUNTED=1" || echo "VENDOR_MOUNTED=0"
""", timeout=30, su=False)
    print("TWRP_CHK:\n" + chk, flush=True)
    assert "IDENT=TB371FC/_a" in chk
    assert "VRO=0" in chk and "VSIZE=580661248" in chk
    assert "NAME=vendor_a" in chk and "VENDOR_MOUNTED=0" in chk

    print(f"PUSH {IMG.name} ({v_size} B) -> /tmp/new_vendor.img", flush=True)
    rc, pout = run([ADB, "-s", SER, "push", str(IMG), "/tmp/new_vendor.img"], 120)
    assert rc == 0, pout
    w = sh(f"""
set -eu
PSHA=$(sha256sum /tmp/new_vendor.img | awk '{{print $1}}')
echo "PUSH_SHA=$PSHA"
test "$PSHA" = "{EXP_V_SHA}"
dd if=/tmp/new_vendor.img of={VPATH} bs=4194304 conv=fsync 2>&1
sync
RSHA=$(dd if={VPATH} bs=4096 count={v_size//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')
echo "TWRP_READBACK=$RSHA"
rm -f /tmp/new_vendor.img
test "$RSHA" = "{EXP_V_SHA}"
""", timeout=120, su=False)
    print(w, flush=True)
    assert f"TWRP_READBACK={EXP_V_SHA}" in w

    print("REBOOT -> Android (Pass 1)", flush=True)
    run([ADB, "-s", SER, "reboot"], 20)
    wait_boot("PASS1")
    verify_pass("PASS1", v_size)

    print("REBOOT -> Android (Pass 2 clean reboot)", flush=True)
    run([ADB, "-s", SER, "reboot"], 20)
    wait_boot("PASS2")
    verify_pass("PASS2", v_size)

    print("V23_HALL_DOUBLE_VERIFY_PASS", flush=True)

if __name__ == "__main__":
    main()
