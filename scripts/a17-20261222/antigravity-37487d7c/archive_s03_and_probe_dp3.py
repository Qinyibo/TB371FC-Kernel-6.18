import json, shutil, sys, time
from pathlib import Path

SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import Pair, adb, root, sh, utc, write, PROOF

# 1. Archive s03 results & receipt
res_src = SCR / "hdr10p_sf_results.json"
res_dst = Path(r"E:\TB371FC-Repair-1219\live-1221-01a2965a-r6\sys-s03-s04\hdr10p_sf_s03_sf10.json")
shutil.copy2(res_src, res_dst)
write(PROOF / "s03.receipt.json", dict(
    boot="AB30-DITHER-GC",
    vendor="TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L",
    system="MEDIA32-HDR10P2-SF10",
    finished=utc(),
    readback=True,
    transport="USB + paired TLS",
    hash="289781872df1b479f399ab9c67202085c951a7bc91f76b5f7bc6620890c37bb9",
    rollback="ec6a9bbb9755619e3dc381c2dbf8bdbe5af7785f09b15775c4acd677510f2ec8",
    surfaceflinger="c3f2962764729af15b46f6e47d4fe605c239fda4c625a683f67bfe0d2d56ab1d",
))
print("ARCHIVED s03 receipt & results")

d = Pair(); t = d.u
# 2. Clean up hdr10p test apk
print("UNINSTALL hdr10ptest:", sh(t, "pm uninstall org.example.hdr10ptest 2>&1 || true").strip())

# 3. Verify V09b 144Hz still intact on s03 + check EGL probe
print("S03_DISPLAY:", sh(t, "dumpsys display | grep -E 'mDefaultRefreshRate:|mDefaultPeakRefreshRate:' | head -n 4").strip())

# 4. Install & run DisplayProbe3.apk to inspect live EGL configs (before V10)
dp3 = Path(r"E:\TB371FC-Repair-1219\live-1221-fc-r5\gpu17\DisplayProbe3.apk")
adb("-t", t, "install", "-t", "-r", str(dp3), timeout=30)
print("DP3_ACTIVITIES:", sh(t, "cmd package resolve-activity --brief org.example.displayprobe.r5").strip())
sh(t, "logcat -c; input keyevent KEYCODE_WAKEUP; sleep 0.4; wm dismiss-keyguard; sleep 0.3")
print("DP3_LAUNCH:", sh(t, "am start -W -n org.example.displayprobe.r5/.MainActivity 2>&1 || am start -W $(cmd package resolve-activity --brief org.example.displayprobe.r5 | tail -n 1)").strip())
time.sleep(2.5)
logs = sh(t, "logcat -d | grep -iE 'DisplayProbe|EGL|RGB10|101010|config|rgb=|visual=' | tail -n 50 || true")
print("DP3_LOGS:\n" + logs)
print("UNINSTALL DP3:", sh(t, "pm uninstall org.example.displayprobe.r5 2>&1 || true").strip())
sh(t, "input keyevent KEYCODE_HOME; input keyevent KEYCODE_SLEEP")
print("WAKE_AFTER:", sh(t, "dumpsys power | grep -m1 mWakefulness=").strip())
