import subprocess, time, re
ADB = r'E:\android-sdk\platform-tools\adb.exe'
def sh(cmd):
    return subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', cmd], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=15).stdout.strip()
print('BEFORE:', sh('su 0 iw phy phy0 wowlan show'))
print('VOL:', sh('cmd media_session volume --get --stream 3 2>&1 || settings get system volume_music_speaker'))
print('DISABLE WIFI...')
sh('svc wifi disable')
time.sleep(3)
print('DURING OFF:', sh('su 0 iw phy phy0 wowlan show'))
print('ENABLE WIFI...')
sh('svc wifi enable')
for i in range(20):
    time.sleep(1)
    ip = sh("ip -o -4 addr show wlan0 scope global | awk '{print $4}' | cut -d/ -f1")
    if ip:
        break
print('RECONNECTED IP:', ip)
print('AFTER:', sh('su 0 iw phy phy0 wowlan show'))
port = sh("dumpsys adb | sed -n 's/^ *tls_port=//p' | head -1")
print('TLS_PORT:', port)
if ip and port:
    c = subprocess.run([ADB, 'connect', f'{ip}:{port}'], capture_output=True, text=True, timeout=10)
    print('CONNECT:', c.stdout.strip(), c.stderr.strip())
print('DEVICES:\n' + subprocess.run([ADB, 'devices', '-l'], capture_output=True, text=True).stdout.strip())
