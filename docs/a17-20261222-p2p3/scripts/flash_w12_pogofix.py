"""Flash W12-POGOFIX to boot_a (single variable, rollback W11-DEVFREQ d0c482d6) and run Pass 1 + Pass 2."""
import hashlib, subprocess, time
from pathlib import Path

ADB = r"<ANDROID_SDK>\platform-tools\adb.exe"
FB = r"<ANDROID_SDK>\platform-tools\fastboot.exe"
SER = "<DEVICE_SERIAL>"
IMG = Path(r"<PROJECT_ROOT>\live-1221-01a2965a-w08\w12-pogofix\boot-W12-POGOFIX-8227dc49.img")
EXP_SIZE = 31690752
EXP_SHA = "8227dc495c8965b80c679e15d92df3ce64d8982191ac310337a110b16352c688"
EXP_V = "3176091dbd6707a0bff7e2db24dfef08eae76488c67638612a67232371d186e1"
EXP_V_BLOCKS = 111783936 // 4096
EXP_S = "79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd"
EXP_S_BLOCKS = 1329352704 // 4096
EXP_FW = "f38d245be9e2a233955746033495be24ffcdedb30cf818a0aaf2521a4f7cf6c6"

def run(args, timeout=90):
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).strip()

def adb_su(script, timeout=90):
    p = subprocess.run([ADB, "-s", SER, "shell", "su", "0", "sh"],
                       input=script, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"adb_su failed ({p.returncode}):\n{p.stdout}\n{p.stderr}")
    return p.stdout.strip()

def wait_boot(label):
    t0 = time.monotonic()
    while time.monotonic() - t0 < 120:
        rc, out = run([ADB, "-s", SER, "shell", "getprop sys.boot_completed"], 10)
        if rc == 0 and out.strip() == "1":
            dt = time.monotonic() - t0
            print(f"{label}_BOOTED in {dt:.1f}s", flush=True)
            time.sleep(3)
            return dt
        time.sleep(1.0)
    raise RuntimeError(f"{label} did not reach boot_completed within 120s")

def verify_pass(label):
    print(f"=== {label} ===", flush=True)
    out = adb_su(f"""
set -eu
echo "BOOT_SHA=$(dd if=/dev/block/by-name/boot_a bs=4096 count={EXP_SIZE//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "VENDOR_SHA=$(dd if=/dev/block/by-name/vendor_a bs=4096 count={EXP_V_BLOCKS} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "SYSTEM_SHA=$(dd if=/dev/block/by-name/system_a bs=4096 count={EXP_S_BLOCKS} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "FW_RRO_SHA=$(sha256sum /vendor/overlay/TB371FCFramework.apk | awk '{{print $1}}')"
echo "SLOT=$(bootctl get-current-slot 2>/dev/null || getprop ro.boot.slot_suffix)"
echo "SVCS=$(service list | wc -l)"
echo "POGO_NODES=$(grep -c '17EF:6175' /proc/bus/input/devices || true)"
echo "INPUT_DEVS=$(grep '^N:' /proc/bus/input/devices | tr '\n' '|')"
echo "I2C_DRV=$(readlink /sys/bus/i2c/devices/13-0060/driver)"
echo "HID_DRV=$(readlink /sys/bus/i2c/devices/13-0060/0018:17EF:6175.*/driver 2>/dev/null || echo DETACHED)"
echo "IRQ_HID=$(grep 'hid-over-i2c' /proc/interrupts | awk '{{print $1,$2}}')"
echo "POGO_PARAMS=$(ls /sys/module/i2c_hid/parameters 2>/dev/null || echo NONE)"
echo "DMESG_POGO:"
dmesg | grep -iE 'tb371fc pogo|17EF:6175' | head -n 15
echo "DUMPSYS_INPUT_SOURCES:"
dumpsys input | sed -n '/Input Reader State/,/Input Classifier State/p' | grep -E '^  Device |Sources:|KeyboardType:|Cursor Controller:'
echo "DUMPSYS_MOUSE_CNT=$(dumpsys input | sed -n '/Input Reader State/,/Input Classifier State/p' | grep -cE 'MOUSE|TOUCHPAD' || true)"
echo "SHOW_IME_HARD=$(settings get secure show_ime_with_hard_keyboard)"
echo "DEFAULT_IME=$(settings get secure default_input_method)"
echo "DMESG_ERRS=$(dmesg | grep -cE 'i2c_hid.*(error|fail)|WARNING:|BUG:|Oops|Call trace' || true)"
input keyevent 224
sleep 0.5
wm dismiss-keyguard
sleep 0.5
echo "SF_RENDER=$(dumpsys SurfaceFlinger --display-id 2>/dev/null | head -n 2; dumpsys display | grep -E 'renderRate=144|hdr10plus=' | head -n 6)"
echo "SF_SPRITE=$(dumpsys SurfaceFlinger --list | grep -iE 'Sprite|Pointer Overlay' | head -n 6)"
echo "POLL=$(cat /sys/class/devfreq/3d00000.gpu/polling_interval)"
echo "LS=$(cat /dev/cpuctl/top-app/cpu.uclamp.latency_sensitive 2>/dev/null || echo NA)"
echo "PPS=$(cat /sys/module/tb371fc_smb1396_pps/parameters/enable)"
echo "JDSP=$(dumpsys media.audio_flinger | grep -c 'James Audio DSP' || true)"
echo "VOL=$(cmd media_session volume --stream 3 --get 2>/dev/null | grep -oE 'volume is [0-9]+')"
echo "IDMAP_STATE=$(cmd overlay dump com.lenovo.tb371fc.framework.overlay | grep -m1 'mState')"
echo "TOMB=$(ls -lt /data/tombstones 2>/dev/null | head -n 3 | tr '\n' ' ')"
input keyevent 3
sleep 0.3
input keyevent 223
echo "{label}_VERIFY_DONE"
""", 120)
    print(out, flush=True)
    assert f"BOOT_SHA={EXP_SHA}" in out
    assert f"VENDOR_SHA={EXP_V}" in out
    assert f"SYSTEM_SHA={EXP_S}" in out
    assert f"FW_RRO_SHA={EXP_FW}" in out
    assert "POGO_NODES=0" in out
    assert "HID_DRV=DETACHED" in out
    assert "DUMPSYS_MOUSE_CNT=0" in out
    assert "POGO_PARAMS=NONE" in out
    assert "tb371fc pogo report id=0x06 status=0x00 online=0" in out
    assert "tb371fc pogo KB disconnected (hid driver detached)" in out
    assert "POLL=20" in out
    assert "LS=1" in out
    assert "PPS=N" in out
    assert "DMESG_ERRS=0" in out
    assert "STATE_ENABLED" in out
    assert "renderRate=144.00 Hz" in out
    assert "hdr10plus=true" in out
    assert "volume is 1" in out
    print(f"{label}_PASS", flush=True)

assert IMG.stat().st_size == EXP_SIZE
assert hashlib.sha256(IMG.read_bytes()).hexdigest() == EXP_SHA

print("PRECHECK: live device before flash", flush=True)
print(adb_su("getprop ro.boot.slot_suffix; grep -c '17EF:6175' /proc/bus/input/devices || true; cat /sys/class/devfreq/3d00000.gpu/polling_interval"), flush=True)

print("STEP 1: Reboot to bootloader", flush=True)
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

print("STEP 2: Flash boot_a W12-POGOFIX", flush=True)
rc, fout = run([FB, "-s", SER, "flash", "boot_a", str(IMG)], 80)
print(fout, flush=True)
assert rc == 0 and "Sending 'boot_a'" in fout and "Writing 'boot_a'" in fout and "Finished. Total time:" in fout
rc, _ = run([FB, "-s", SER, "reboot"], 15)
assert rc == 0

wait_boot("PASS1")
verify_pass("PASS1")

print("STEP 3: Clean reboot for Pass 2", flush=True)
run([ADB, "-s", SER, "reboot"], 20)
time.sleep(5)
wait_boot("PASS2")
verify_pass("PASS2")
print("W12_POGOFIX_DOUBLE_VERIFY_ALL_PASS", flush=True)
