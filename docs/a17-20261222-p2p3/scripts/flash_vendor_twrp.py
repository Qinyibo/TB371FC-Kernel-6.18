"""Generic single-variable vendor_a flash via TWRP with exact readback verification."""
import hashlib, re, subprocess, sys, time
from pathlib import Path

ADB = r"<ANDROID_SDK>\platform-tools\adb.exe"
FB = r"<ANDROID_SDK>\platform-tools\fastboot.exe"
SER = "<DEVICE_SERIAL>"
VPATH = "/dev/block/mapper/vendor_a"
SPATH = "/dev/block/mapper/system_a"
BPATH = "/dev/block/by-name/boot_a"

def run(args, timeout=90):
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).strip()

def adb_shell_stdin(script, timeout=90, su=False):
    cmd = [ADB, "-s", SER, "shell", "su 0 sh" if su else "sh"]
    p = subprocess.run(cmd, input=script.replace("\r\n", "\n"), text=True,
                       capture_output=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(f"shell failed ({p.returncode}): {p.stdout}\n{p.stderr}")
    return (p.stdout + p.stderr).strip()

def main():
    img = Path(sys.argv[1])
    exp_v_sha = sys.argv[2]
    old_v_sha = sys.argv[3]
    exp_b_size = int(sys.argv[4])
    exp_b_sha = sys.argv[5]
    exp_s_size = int(sys.argv[6])
    exp_s_sha = sys.argv[7]
    v_size = img.stat().st_size
    assert v_size % 4096 == 0 and v_size <= 580661248
    assert hashlib.sha256(img.read_bytes()).hexdigest() == exp_v_sha

    from_fb = "--from-fastboot" in sys.argv
    if not from_fb:
        print(f"PRECHECK: target={img.name} size={v_size} sha={exp_v_sha[:8]}", flush=True)
        pre = adb_shell_stdin(f"""
set -eu
echo "OLD_V=$(dd if={VPATH} bs=4096 count={int(sys.argv[8])//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "SLOT=$(bootctl get-current-slot)/$(bootctl is-slot-marked-successful 0)"
""", timeout=90, su=True)
        print(pre, flush=True)
        assert f"OLD_V={old_v_sha}" in pre, f"unexpected current vendor: {pre}"
        print("REBOOT -> recovery (TWRP)", flush=True)
        run([ADB, "-s", SER, "reboot", "recovery"], 20)
    else:
        print(f"PRECHECK (--from-fastboot): target={img.name} size={v_size} sha={exp_v_sha[:8]}", flush=True)
        rc, fb_out = run([FB, "-s", SER, "reboot", "recovery"], 20)
        print("fastboot reboot recovery:", rc, fb_out, flush=True)
        assert rc == 0

    tw_ok = False
    hopped = from_fb
    for _ in range(110):
        rc, st = run([ADB, "-s", SER, "get-state"], 10)
        if rc == 0 and st.strip() == "recovery":
            tw_ok = True
            break
        if not hopped:
            _, fbd = run([FB, "devices"], 5)
            if SER in fbd:
                hopped = True
                rc, fb_out = run([FB, "-s", SER, "reboot", "recovery"], 20)
                print("bootloader hop -> fastboot reboot recovery:", rc, fb_out, flush=True)
        time.sleep(0.8)
    assert tw_ok, "TWRP did not come up within 90s"
    time.sleep(2)

    chk = adb_shell_stdin(f"""
set -eu
echo "IDENT=$(getprop ro.product.device)/$(getprop ro.boot.slot_suffix)"
echo "VRO=$(blockdev --getro {VPATH})"
echo "VSIZE=$(blockdev --getsize64 {VPATH})"
DM=$(readlink -f {VPATH} | xargs basename)
echo "DM=$DM NAME=$(cat /sys/block/$DM/dm/name) HOLDERS=$(ls -A /sys/block/$DM/holders || true)"
mount | grep -E ' /vendor ' && echo "VENDOR_MOUNTED=1" || echo "VENDOR_MOUNTED=0"
""", timeout=30, su=False)
    print(chk, flush=True)
    assert "IDENT=TB371FC/_a" in chk
    assert "VRO=0" in chk and "VSIZE=580661248" in chk
    assert "NAME=vendor_a" in chk and "VENDOR_MOUNTED=0" in chk

    print(f"PUSH {img.name} -> /tmp/new_vendor.img", flush=True)
    rc, pout = run([ADB, "-s", SER, "push", str(img), "/tmp/new_vendor.img"], 120)
    assert rc == 0, pout
    w = adb_shell_stdin(f"""
set -eu
PSHA=$(sha256sum /tmp/new_vendor.img | awk '{{print $1}}')
echo "PUSH_SHA=$PSHA"
test "$PSHA" = "{exp_v_sha}"
dd if=/tmp/new_vendor.img of={VPATH} bs=4194304 conv=fsync 2>&1
sync
RSHA=$(dd if={VPATH} bs=4096 count={v_size//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')
echo "TWRP_READBACK=$RSHA"
rm -f /tmp/new_vendor.img
test "$RSHA" = "{exp_v_sha}"
""", timeout=120, su=False)
    print(w, flush=True)
    assert f"TWRP_READBACK={exp_v_sha}" in w

    print("REBOOT -> Android", flush=True)
    run([ADB, "-s", SER, "reboot"], 20)
    t0 = time.monotonic()
    booted = False
    while time.monotonic() - t0 < 120:
        rc, out = run([ADB, "-s", SER, "shell", "getprop sys.boot_completed"], 10)
        if rc == 0 and out.strip() == "1":
            booted = True
            break
        time.sleep(1.0)
    assert booted, "Device did not reach boot_completed within 120s"
    print(f"BOOTED in {time.monotonic()-t0:.1f}s", flush=True)
    time.sleep(4)

    ver = adb_shell_stdin(f"""
set -eu
echo "BOOT_SHA=$(dd if={BPATH} bs=4096 count={exp_b_size//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "VENDOR_SHA=$(dd if={VPATH} bs=4096 count={v_size//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "SYSTEM_SHA=$(dd if={SPATH} bs=4096 count={exp_s_size//4096} 2>/dev/null | sha256sum | awk '{{print $1}}')"
echo "SLOT=$(bootctl get-current-slot)/$(bootctl is-slot-marked-successful 0)"
echo "SVCS=$(service list | wc -l)"
echo "PPS=$(cat /sys/module/tb371fc_smb1396_pps/parameters/enable)"
echo "POLL=$(cat /sys/class/devfreq/3d00000.gpu/polling_interval)"
echo "LS=$(cat /dev/cpuctl/top-app/cpu.uclamp.latency_sensitive)"
echo "VOL=$(cmd media_session volume --stream 3 --get 2>/dev/null | grep -oE 'volume is [0-9]+')"
echo "POWER_PID=$(pidof android.hardware.power-service.tb371fc || echo NONE)"
echo "POWER_LOG=$(logcat -d | grep -iE 'TB371FC-Power|TB371FC-ADPF|power-aidl' | tail -n 10)"
echo "HINT_MGR=$(dumpsys performance_hint 2>&1 | head -n 15)"
""", timeout=120, su=True)
    print(ver, flush=True)
    assert f"BOOT_SHA={exp_b_sha}" in ver
    assert f"VENDOR_SHA={exp_v_sha}" in ver
    assert f"SYSTEM_SHA={exp_s_sha}" in ver
    assert "SLOT=0/1" in ver
    assert "PPS=N" in ver
    assert "POWER_PID=NONE" not in ver
    print("VENDOR_FLASH_AND_VERIFY_PASS", flush=True)

if __name__ == "__main__":
    main()
