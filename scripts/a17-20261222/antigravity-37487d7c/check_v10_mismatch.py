import sys
from pathlib import Path
SCR = Path(r"<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch")
sys.path.insert(0, str(SCR))
from boot_flash import Pair, root
d = Pair(); t = d.u
print("=== MISMATCH LOGCAT ===")
print(root(t, "logcat -d | grep -i 'Native format mismatch' | head -n 10 || true"))
print("=== CHECK V10 EGL/MISMATCH ERRORS ===")
print(root(t, "logcat -d | grep -iE 'libEGL_mesa|EGL_BAD_|dri2_create|DRI2:' | tail -n 15 || true"))
