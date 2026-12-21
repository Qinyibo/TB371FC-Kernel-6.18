import subprocess, time

ADB = r'E:\android-sdk\platform-tools\adb.exe'
p = subprocess.Popen([ADB, '-s', '<DEVICE_SERIAL>', 'shell',
                      "su 0 timeout 5 tcpdump -i wlan0 -nn -c 12 'host <LAN_IP> and port 36043'"],
                     stdout=subprocess.PIPE, stderr=subprocess.PIPE)
time.sleep(1.0)
r = subprocess.run([ADB, '-s', '<LAN_IP>:36043', 'shell', 'echo TLS_FLAG_TEST'],
                   capture_output=True, text=True, timeout=5)
print('TLS_CMD:', r.returncode, r.stdout.strip())
out, err = p.communicate(timeout=8)
print(out.decode('utf-8', 'replace'))
if err:
    print('ERR:', err.decode('utf-8', 'replace').strip())
