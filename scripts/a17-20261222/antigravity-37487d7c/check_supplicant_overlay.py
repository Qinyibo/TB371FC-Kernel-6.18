import subprocess

ADB = r'E:\android-sdk\platform-tools\adb.exe'
cmds = r"""
echo '=== SUPPLICANT OVERLAY CHECK ==='
grep -aoE '[a-zA-Z0-9_./-]*overlay[a-zA-Z0-9_./-]*' /vendor/bin/hw/wpa_supplicant 2>/dev/null | sort -u | head -40
grep -aoE '[a-zA-Z0-9_./-]*wpa_supplicant[a-zA-Z0-9_./-]*' /vendor/bin/hw/wpa_supplicant 2>/dev/null | sort -u | head -40
echo '=== WIFI SERVICE / APEX CHECK ==='
grep -aoE '[a-zA-Z0-9_./-]*supplicant_overlay[a-zA-Z0-9_./-]*' /vendor/bin/hw/android.hardware.wifi-service /vendor/bin/hw/wpa_supplicant 2>/dev/null | sort -u
grep -aoE '[a-zA-Z0-9_./-]*wowlan[a-zA-Z0-9_./-]*' /vendor/bin/hw/wpa_supplicant 2>/dev/null | sort -u | head -30
echo '=== SUPPLICANT DUMP / LOGCAT ==='
logcat -d -b main,system | grep -iE 'wpa_supplicant.*(overlay|wowlan|conf|error|fail)' | tail -25
echo '=== IW WOWLAN ==='
iw phy phy0 wowlan show
echo '=== CHECK WIFI APEX ==='
ls -la /apex/com.android.wifi/etc /apex/com.android.wifi/javalib 2>/dev/null
echo '=== DONE ==='
""".replace('\r\n', '\n')

res = subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', 'su 0 sh'], input=cmds.encode('utf-8'), capture_output=True, timeout=20)
print(res.stdout.decode('utf-8', 'replace'))
if res.stderr:
    print('STDERR:', res.stderr.decode('utf-8', 'replace')[:400])
