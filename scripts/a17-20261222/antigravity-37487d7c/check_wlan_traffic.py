import subprocess, time

ADB = r'E:\android-sdk\platform-tools\adb.exe'
cmds = r"""
echo '=== SS -TNP / -UNP ==='
ss -tnp 2>/dev/null || netstat -tnp 2>/dev/null
ss -unp 2>/dev/null || netstat -unp 2>/dev/null
echo '=== IW WOWLAN ==='
iw phy phy0 wowlan show
echo '=== CHECK TCPDUMP / IP ==='
which tcpdump 2>&1 || true
ip neigh show dev wlan0
cat /proc/net/arp
echo '=== WOW STATS / RX COUNTERS (5s idle) ==='
cat /sys/class/net/wlan0/statistics/rx_packets /sys/class/net/wlan0/statistics/tx_packets /sys/class/net/wlan0/statistics/multicast
sleep 5
cat /sys/class/net/wlan0/statistics/rx_packets /sys/class/net/wlan0/statistics/tx_packets /sys/class/net/wlan0/statistics/multicast
echo '=== CHECK LOGCAT WIFI / ADBD ==='
logcat -d -t 50 | grep -iE 'adbd|wpa_supplicant|wifi|netd|mdns|dhcp|keepalive' | tail -20 || true
echo '=== DONE ==='
""".replace('\r\n', '\n')

res = subprocess.run([ADB, '-s', '<DEVICE_SERIAL>', 'shell', 'su 0 sh'], input=cmds.encode('utf-8'), capture_output=True, timeout=25)
print(res.stdout.decode('utf-8', 'replace'))
if res.stderr:
    print('STDERR:', res.stderr.decode('utf-8', 'replace')[:400])
