import hashlib, subprocess, zipfile, os, sys

SCR = r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch"
live_apk = os.path.join(SCR, "live_TB371FCFramework.apk")
cand_apk = r"E:\TB371FC-Repair-1219\live-1221-fc-r5\perf\16-candidate-unsigned.apk"
v08_img = r"E:\TB371FC-Repair-1219\live-1221-01a2965a-r6\vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01\vendor-TU03-HWC02-DC-AUD02-HDR10PB-JDSP01.img"

print("=== ADB DEVICES ===")
r = subprocess.run(["adb", "devices", "-l"], capture_output=True, text=True)
print(r.stdout.strip())

# pick first device
devs = [l.split()[0] for l in r.stdout.splitlines()[1:] if "\tdevice" in l or " device " in l]
if devs:
    d = devs[0]
    print("USING:", d)
    p = subprocess.run(["adb", "-s", d, "pull", "/vendor/overlay/TB371FCFramework.apk", live_apk], capture_output=True, text=True)
    print("PULL:", p.returncode, p.stdout.strip(), p.stderr.strip())
    if os.path.exists(live_apk):
        b = open(live_apk, "rb").read()
        print("LIVE_APK:", len(b), hashlib.sha256(b).hexdigest())
        with zipfile.ZipFile(live_apk) as z:
            print("LIVE_APK_NAMES:", z.namelist())
            for n in z.namelist():
                if n.upper().endswith(".RSA") or n.upper().endswith(".EC") or n.upper().endswith(".DSA"):
                    cert_path = os.path.join(SCR, "live_cert.rsa")
                    open(cert_path, "wb").write(z.read(n))
                    print("EXTRACTED_CERT:", n, len(z.read(n)))
    if os.path.exists(cand_apk):
        cb = open(cand_apk, "rb").read()
        print("CAND_APK:", len(cb), hashlib.sha256(cb).hexdigest())
        with zipfile.ZipFile(cand_apk) as z:
            print("CAND_APK_NAMES:", z.namelist())
    print("=== QUICK STATE ===")
    sh = """
    echo "BOOT_ID=$(cat /proc/sys/kernel/random/boot_id)"
    echo "WAKE=$(dumpsys power | grep -m1 mWakefulness=)"
    echo "KEYGUARD=$(dumpsys window | grep -m1 -E 'mDreamingLockscreen=|isStatusBarKeyguard=|showing=')"
    echo "MODES=$(dumpsys display | grep -m3 'mDefaultRefreshRate\|mDefaultPeakRefreshRate\|renderRate')"
    echo "VIDEO_NODES=$(ls -l /dev/video* 2>/dev/null)"
    echo "VOL=$(cmd media_session volume --stream 3 --get 2>&1 || true)"
    echo "BAT=$(cat /sys/class/power_supply/battery/capacity /sys/class/power_supply/battery/voltage_now 2>/dev/null | tr '\\n' ' ')"
    """
    q = subprocess.run(["adb", "-s", d, "shell", sh], capture_output=True, text=True)
    print(q.stdout.strip())
print("V08_EXISTS:", os.path.exists(v08_img), os.path.getsize(v08_img) if os.path.exists(v08_img) else 0)
