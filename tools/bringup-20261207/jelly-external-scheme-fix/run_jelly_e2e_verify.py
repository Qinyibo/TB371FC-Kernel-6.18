#!/usr/bin/env python3
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ADB = r"D:\reinstall-backup-20261110\TB371FC-ROM-R91-20261011\tools\adb.exe"
SER = "TB371FC-LINUX618-DIAG"
OUT = Path(r"D:\capture\TB371FC-JELLY-FIX")
JELLY_APK = OUT / r"android_packages_apps_Jelly\app\build\outputs\apk\debug\app-debug.apk"
HANDLER_APK = OUT / "tb371fc-scheme-handler.apk"

def adb(*args, check=True):
    r = subprocess.run([ADB, "-s", SER, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"adb {args} failed: {r.stdout}\n{r.stderr}")
    return r.stdout.strip()

def dump_state(name):
    adb("shell", f"uiautomator dump /data/local/tmp/{name}.xml")
    p = OUT / f"{name}.xml"
    adb("pull", f"/data/local/tmp/{name}.xml", str(p))
    root = ET.parse(p).getroot()
    url, snack, handler_txt, focus_pkg = "", "", "", ""
    for e in root.iter("node"):
        rid = e.attrib.get("resource-id", "")
        txt = e.attrib.get("text", "")
        pkg = e.attrib.get("package", "")
        if "autoCompleteTextView" in rid:
            url = txt
        if "snackbar_text" in rid:
            snack = txt
        if pkg == "com.tb371fc.baidutest" and txt:
            handler_txt = txt
        if pkg and not pkg.startswith("com.android.systemui") and not focus_pkg:
            focus_pkg = pkg
    return {"pkg": focus_pkg, "url": url, "snackbar": snack, "handler": handler_txt}

log = []
def rec(msg):
    print(msg, flush=True)
    log.append(msg)

# Before-fix summary
b = ET.parse(OUT / "jelly_before.xml").getroot()
b_url = next((e.attrib.get("text", "") for e in b.iter("node") if "autoCompleteTextView" in e.attrib.get("resource-id", "")), "")
rec(f"[BEFORE FIX stock org.lineageos.jelly] url={b_url!r} (REPLACED BY BROKEN SCHEME -> ERR_UNKNOWN_URL_SCHEME)")
assert b_url == "baiduboxapp://utils?src=auto"

# Ensure handler app is uninstalled
adb("uninstall", "com.tb371fc.baidutest", check=False)
adb("reverse", "tcp:18080", "tcp:18080")

# Test 1: No handler, auto-redirect -> blocked silently, stays on index.html
adb("shell", "am force-stop org.lineageos.jelly.dev; am start -a android.intent.action.VIEW -d http://127.0.0.1:18080/index.html -n org.lineageos.jelly.dev/org.lineageos.jelly.MainActivity")
time.sleep(3.0)
st1 = dump_state("t1_auto_no_handler")
rec(f"[TEST 1: Auto-redirect, NO handler] {st1}")
assert st1["url"] == "http://127.0.0.1:18080/index.html" and st1["snackbar"] == ""

# Test 2: No handler, manual click -> shows brief snackbar once, stays on index.html
adb("shell", "input tap 920 530")
time.sleep(1.2)
st2 = dump_state("t2_manual_no_handler")
rec(f"[TEST 2: Manual click, NO handler] {st2}")
assert st2["url"] == "http://127.0.0.1:18080/index.html" and st2["snackbar"] != ""

# Test 3: Intent with VALID HTTP fallback -> loads fallback_ok.html, then BACK returns to index.html
time.sleep(2.5)
adb("shell", "input tap 920 1200")
time.sleep(2.0)
st3 = dump_state("t3_intent_valid_fallback")
rec(f"[TEST 3: Intent valid HTTP fallback] {st3}")
assert st3["url"] == "http://127.0.0.1:18080/fallback_ok.html"

adb("shell", "input keyevent 4")
time.sleep(1.8)
st3b = dump_state("t3b_back")
rec(f"[TEST 3b: Back button] {st3b}")
assert st3b["url"] == "http://127.0.0.1:18080/index.html"

# Test 4: Intent with INVALID javascript: fallback -> rejected, shows snackbar, stays on index.html
adb("shell", "input tap 920 1870")
time.sleep(1.2)
st4 = dump_state("t4_intent_invalid_fallback")
rec(f"[TEST 4: Intent invalid JS fallback] {st4}")
assert st4["url"] == "http://127.0.0.1:18080/index.html" and st4["snackbar"] != ""

# Test 5: Normal HTTP 302 redirect -> loads redirect_target.html
time.sleep(2.5)
adb("shell", "input tap 920 2540")
time.sleep(2.0)
st5 = dump_state("t5_http_302")
rec(f"[TEST 5: Normal HTTP 302 redirect] {st5}")
assert st5["url"] == "http://127.0.0.1:18080/redirect_target.html"

# Test 6 & 7: WITH test handler app installed
adb("install", "-r", "-t", str(HANDLER_APK))
adb("shell", "am force-stop org.lineageos.jelly.dev; am force-stop com.tb371fc.baidutest; am start -a android.intent.action.VIEW -d http://127.0.0.1:18080/index.html -n org.lineageos.jelly.dev/org.lineageos.jelly.MainActivity")
time.sleep(3.0)
st6 = dump_state("t6_auto_with_handler")
rec(f"[TEST 6: Auto-redirect, WITH handler] {st6}")
assert st6["pkg"] == "org.lineageos.jelly.dev" and st6["url"] == "http://127.0.0.1:18080/index.html" and st6["handler"] == ""

adb("shell", "input tap 920 530")
time.sleep(2.0)
st7 = dump_state("t7_manual_with_handler")
rec(f"[TEST 7: Manual click, WITH handler] {st7}")
assert st7["pkg"] == "com.tb371fc.baidutest" and "baiduboxapp://utils?src=manual" in st7["handler"]

# Cleanup test handler app
adb("uninstall", "com.tb371fc.baidutest", check=False)
rec("\n=== ALL 7 JELLY E2E ACCEPTANCE TESTS PASSED 100%! ===")
(OUT / "verification_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
