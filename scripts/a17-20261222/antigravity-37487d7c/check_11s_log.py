import subprocess
ADB = r'E:\android-sdk\platform-tools\adb.exe'
cmds = r"""
echo '=== WOW ==='
iw phy phy0 wowlan show
echo '=== LOGCAT ==='
logcat -d -t 400 | grep -E 'adbd|MdnsReply|wpa_supplicant|CTRL-EVENT' | tail -45
echo '=== SOCK ==='
ss -tnp
echo '=== ADB DEVICES ==='
""".replace('\r\n', '\n')
p = subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', 'su 0 sh'], input=cmds.encode('utf-8'), capture_output=True, timeout=15)
print(p.stdout.decode('utf-8', 'replace'))
d = subprocess.run([ADB, 'devices', '-l'], capture_output=True, text=True, timeout=8)
print(d.stdout)
