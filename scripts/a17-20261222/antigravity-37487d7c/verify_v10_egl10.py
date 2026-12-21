import sys
from pathlib import Path
SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import Pair, adb, sh, root

d = Pair(); t = d.u
adb("-t", t, "push", SCR / "probes/egl_configs_probe", "/data/local/tmp/egl_configs_probe", timeout=15)
out = sh(t, "chmod 755 /data/local/tmp/egl_configs_probe && /data/local/tmp/egl_configs_probe; rm -f /data/local/tmp/egl_configs_probe")
print("=== EGL CONFIGS AFTER V10 ===")
print(out)
(SCR / "egl_configs_after_v10.txt").write_text(out, encoding="utf-8")
print("=== CHECK HEALTH & MISMATCH ===")
print(root(t, r"""
echo "TOMBSTONES=$(ls -t /data/tombstones | head -n 4 | tr '\n' ' ')"
echo "MISMATCH=$(logcat -d | grep -ci 'Native format mismatch' || true)"
echo "GPU_SUMMARY:"
dumpsys gpu | grep -E 'glLoadingCount|vkLoadingCount|vulkanVersion|glesVersion|egl' | head -n 10
echo "DISP_DEFAULT:"
dumpsys display | grep -E 'mDefaultRefreshRate:|mDefaultPeakRefreshRate:' | head -n 4
echo "VOL=$(cmd media_session volume --stream 3 --get 2>&1 | tail -n 1 || true)"
echo "WAKE=$(dumpsys power | grep -m1 mWakefulness=)"
"""))
