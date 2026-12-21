import subprocess, time, secrets, shlex, re, json
from pathlib import Path

ADB = r'E:\android-sdk\platform-tools\adb.exe'
OUT = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
SERIAL = '<DEVICE_SERIAL>'

def adb(*args, timeout=15):
    p = subprocess.run([ADB, *args], capture_output=True, timeout=timeout)
    return p.returncode, p.stdout.decode('utf-8', 'replace').replace('\r', '').strip()

def rows():
    _, out = adb('devices', '-l', timeout=8)
    return re.findall(r'^(\S+)\s+(\S+)[^\n]*\btransport_id:(\d+)', out, re.M)

def pick_pair():
    r = rows()
    u = [t for s, st, t in r if st == 'device' and s == SERIAL]
    w = [t for s, st, t in r if st == 'device' and ':' in s]
    assert len(u) == 1 and len(w) == 1, r
    return u[0], w[0]

def pick_usb():
    r = rows()
    u = [t for s, st, t in r if st == 'device' and s == SERIAL]
    return u[0] if len(u) == 1 else None

def root(t, cmd, timeout=15):
    p = subprocess.run([ADB, '-t', str(t), 'shell', 'su 0 sh'],
                       input=cmd.replace('\r\n', '\n').encode('utf-8'),
                       capture_output=True, timeout=timeout)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode('utf-8', 'replace'))
    return p.stdout.decode('utf-8', 'replace').replace('\r', '').strip()

def nonce(t, sec=6):
    tok = secrets.token_hex(5)
    t0 = time.monotonic()
    rc, out = adb('-t', str(t), 'shell', 'printf ' + tok, timeout=sec)
    return dict(ok=(rc == 0 and out == tok), elapsed=round(time.monotonic() - t0, 3))

def snap(t):
    txt = root(t, """
set +e
echo success=$(cat /sys/power/suspend_stats/success)
echo fail=$(cat /sys/power/suspend_stats/fail)
echo reason=$(cat /sys/kernel/wakeup_reasons/last_resume_reason|head -2|tr '\\n' ';')
echo duration=$(cat /sys/kernel/wakeup_reasons/last_suspend_time)
echo rtc=$(cat /sys/class/rtc/rtc0/wakealarm)
echo deauth=$(dmesg|grep -c 'wlan0: deauthenticating')
echo assoc=$(dmesg|grep -c 'wlan0: associated')
echo fw=$(dmesg|grep -c 'mhi0: Requested to power ON')
echo tls_port=$(dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1)
echo ip=$(ip -o -4 addr show wlan0 scope global | awk '{print $4}' | cut -d/ -f1)
echo adbd=$(pidof adbd)
echo wake_lock=$(cat /sys/power/wake_lock)
echo wow=$(iw phy phy0 wowlan show|head -1)
exit 0
""")
    return dict(x.split('=', 1) for x in txt.splitlines() if '=' in x)

def run_one(name, wow_cmd, rtc_sec, probe, probe_after_sleep):
    u, w = pick_pair()
    root(u, 'echo 0 > /sys/class/rtc/rtc0/wakealarm')
    root(u, wow_cmd)
    pre = snap(u)
    assert nonce(w)['ok']
    settle = 4
    shell = f"""set -eux
exec </dev/null >/data/local/tmp/cmp.log 2>&1
u=/sys/class/udc/a600000.usb/soft_connect
wl=w01cmp
rtcwake -u -d /dev/rtc0 -m no -s {rtc_sec + settle}
alarm=$(cat /sys/class/rtc/rtc0/wakealarm)
restore(){{
  trap - EXIT
  echo "RESTORE"
  echo "$wl" > /sys/power/wake_unlock 2>/dev/null || true
  echo connect > "$u"
  if test "$(cat /sys/class/rtc/rtc0/wakealarm)" = "$alarm"; then echo 0 > /sys/class/rtc/rtc0/wakealarm; fi
}}
trap restore EXIT
echo "$wl" > /sys/power/wake_lock
echo disconnect > "$u"
echo "DISCONNECTED $(date +%s.%N)"
sleep {settle}
echo "AFTER_SLEEP $(date +%s.%N)"
echo "$wl" > /sys/power/wake_unlock
echo "UNLOCKED"
echo mem > /sys/power/state || echo "MEM_RC=$?"
echo "AFTER_MEM"
"""
    cmd = 'nohup setsid sh -c ' + shlex.quote(shell) + ' </dev/null >/dev/null 2>&1 &'
    print(f'\n--- RUN {name} probe={probe} settle={settle}s rtc={rtc_sec}s ---', flush=True)
    start = time.monotonic()
    subprocess.Popen([ADB, '-t', str(u), 'shell', 'su 0 sh -c ' + shlex.quote(cmd)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    gone = False
    ev = None
    trig = None
    usb_at = None
    u2 = None
    while time.monotonic() - start < rtc_sec + settle + 35:
        el = time.monotonic() - start
        u2 = pick_usb()
        if not u2:
            gone = True
        if gone and u2:
            usb_at = round(el, 3)
            break
        if gone and probe == 'adb' and ev is None and el >= settle + probe_after_sleep:
            trig = round(el, 3)
            try:
                ev = nonce(w, 8)
            except Exception as e:
                ev = dict(ok=False, err=str(e))
            print(f'SENT adb at t={trig}s (in_sleep~{probe_after_sleep}s) -> {ev}', flush=True)
        time.sleep(0.2)
    assert u2, 'USB did not return!'
    post = snap(u2)
    cmp_log = root(u2, 'cat /data/local/tmp/cmp.log 2>/dev/null || true')
    print('CMP_LOG:\n' + cmp_log, flush=True)
    tls_ok = nonce(w, 4)
    tr = root(u2, "dmesg | grep -E 'PM: suspend (entry|exit)|pm_system_irq_wakeup|Resume caused by IRQ|deauthenticating|associated|Requested to power ON' | tail -8")
    res = dict(name=name, probe=probe, usbAt=usb_at, triggerAt=trig, event=ev,
               success_delta=int(post['success'])-int(pre['success']),
               fail_delta=int(post['fail'])-int(pre['fail']),
               fw_delta=int(post['fw'])-int(pre['fw']),
               deauth_delta=int(post['deauth'])-int(pre['deauth']),
               assoc_delta=int(post['assoc'])-int(pre['assoc']),
               same_adbd=pre['adbd']==post['adbd'],
               same_ip=pre['ip']==post['ip'],
               same_port=pre['tls_port']==post['tls_port'],
               duration=post['duration'], reason=post['reason'],
               wake_lock=post['wake_lock'], tls_after=tls_ok, trace=tr.splitlines())
    print(json.dumps({k: v for k, v in res.items() if k != 'trace'}, indent=2))
    print('TRACE:\n  ' + '\n  '.join(res['trace'][-6:]))
    return res

if __name__ == '__main__':
    u, _ = pick_pair()
    port = int(root(u, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1"))
    hi, lo = f'{(port>>8)&0xff:02x}', f'{port&0xff:02x}'
    b_psh = ['45'] + ['-']*8 + ['06'] + ['-']*12 + [hi, lo] + ['-']*9 + ['18']
    b_syn = ['45'] + ['-']*8 + ['06'] + ['-']*12 + [hi, lo] + ['-']*9 + ['02']
    tcp_port_cmd = f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns 14+{":".join(b_psh)} 14+{":".join(b_syn)}'
    b_any_psh = ['45'] + ['-']*8 + ['06'] + ['-']*23 + ['18']
    b_any_syn = ['45'] + ['-']*8 + ['06'] + ['-']*23 + ['02']
    tcp_any_cmd = f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns 14+{":".join(b_any_psh)} 14+{":".join(b_any_syn)}'
    w01_cmd = 'iw phy phy0 wowlan enable disconnect gtk-rekey-failure'

    results = []
    try:
        results.append(run_one('tcp_any_quiet_18s', tcp_any_cmd, 18, 'none', 0))
        time.sleep(2)
        results.append(run_one('tcp_any_wake_adb_7s', tcp_any_cmd, 22, 'adb', 7))
        time.sleep(2)
        results.append(run_one('w01_default_mac_quiet_18s', w01_cmd, 18, 'none', 0))
    finally:
        u2 = pick_usb()
        if u2:
            root(u2, 'iw phy phy0 wowlan disable; echo w01cmp > /sys/power/wake_unlock 2>/dev/null || true; echo 0 > /sys/class/rtc/rtc0/wakealarm')
    (OUT / 'w01_clean_compare.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
