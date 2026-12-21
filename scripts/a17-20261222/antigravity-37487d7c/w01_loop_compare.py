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

def run_loop(name, wow_cmd, rtc_sec, max_iters, probe=None, probe_at=0):
    u, w = pick_pair()
    root(u, 'echo 0 > /sys/class/rtc/rtc0/wakealarm; rm -f /data/local/tmp/loop.log')
    root(u, wow_cmd)
    pre_port = root(u, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1")
    pre_adbd = root(u, 'pidof adbd')
    pre_ip = root(u, "ip -o -4 addr show wlan0 scope global | awk '{print $4}' | cut -d/ -f1")
    pre_fw = int(root(u, "dmesg|grep -c 'mhi0: Requested to power ON' || true"))
    pre_deauth = int(root(u, "dmesg|grep -c 'wlan0: deauthenticating' || true"))
    pre_assoc = int(root(u, "dmesg|grep -c 'wlan0: associated' || true"))
    pre_succ = int(root(u, "cat /sys/power/suspend_stats/success"))
    assert nonce(w)['ok']

    shell = f"""set -eu
exec </dev/null >/data/local/tmp/loop.log 2>&1
u=/sys/class/udc/a600000.usb/soft_connect
rtcwake -u -d /dev/rtc0 -m no -s {rtc_sec}
alarm=$(cat /sys/class/rtc/rtc0/wakealarm)
restore(){{
  trap - EXIT
  echo connect > "$u"
  if test "$(cat /sys/class/rtc/rtc0/wakealarm)" = "$alarm"; then echo 0 > /sys/class/rtc/rtc0/wakealarm; fi
  echo "RESTORED"
}}
trap restore EXIT
echo disconnect > "$u"
i=1
while [ $i -le {max_iters} ]; do
  echo "ITER=$i ENTER $(date +%s.%N)"
  echo mem > /sys/power/state || echo "MEM_ERR=$?"
  dur=$(cat /sys/kernel/wakeup_reasons/last_suspend_time)
  rsn=$(cat /sys/kernel/wakeup_reasons/last_resume_reason | head -1)
  echo "ITER=$i EXIT dur=[$dur] rsn=[$rsn] $(date +%s.%N)"
  case "$rsn" in
    *rtc_alarm*) break ;;
  esac
  i=$((i + 1))
done
"""
    cmd = 'nohup setsid sh -c ' + shlex.quote(shell) + ' </dev/null >/dev/null 2>&1 &'
    print(f'\n=== LOOP {name} rtc={rtc_sec}s max_iters={max_iters} probe={probe}@{probe_at}s ===', flush=True)
    start = time.monotonic()
    subprocess.Popen([ADB, '-t', str(u), 'shell', 'su 0 sh -c ' + shlex.quote(cmd)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    gone = False
    ev = None
    trig = None
    usb_at = None
    u2 = None
    while time.monotonic() - start < rtc_sec + 40:
        el = time.monotonic() - start
        u2 = pick_usb()
        if not u2:
            gone = True
        if gone and u2:
            usb_at = round(el, 3)
            break
        if gone and probe == 'adb' and ev is None and el >= probe_at:
            trig = round(el, 3)
            ev = nonce(w, 8)
            print(f'SENT adb at t={trig}s -> {ev}', flush=True)
        time.sleep(0.2)
    assert u2, 'USB did not return!'
    loop_log = root(u2, 'cat /data/local/tmp/loop.log; rm -f /data/local/tmp/loop.log')
    post_port = root(u2, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1")
    post_adbd = root(u2, 'pidof adbd')
    post_ip = root(u2, "ip -o -4 addr show wlan0 scope global | awk '{print $4}' | cut -d/ -f1")
    post_fw = int(root(u2, "dmesg|grep -c 'mhi0: Requested to power ON' || true"))
    post_deauth = int(root(u2, "dmesg|grep -c 'wlan0: deauthenticating' || true"))
    post_assoc = int(root(u2, "dmesg|grep -c 'wlan0: associated' || true"))
    post_succ = int(root(u2, "cat /sys/power/suspend_stats/success"))
    tls_after = nonce(w, 4)
    print(loop_log, flush=True)
    res = dict(name=name, usbAt=usb_at, triggerAt=trig, event=ev,
               success_delta=post_succ-pre_succ, fw_delta=post_fw-pre_fw,
               deauth_delta=post_deauth-pre_deauth, assoc_delta=post_assoc-pre_assoc,
               same_adbd=pre_adbd==post_adbd, same_ip=pre_ip==post_ip, same_port=pre_port==post_port,
               tls_after=tls_after, log=loop_log.splitlines())
    print('SUMMARY:', {k: v for k, v in res.items() if k != 'log'}, flush=True)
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

    out = []
    try:
        out.append(run_loop('tcp_port_quiet_20s', tcp_port_cmd, 20, 6))
        time.sleep(2)
        out.append(run_loop('tcp_any_quiet_20s', tcp_any_cmd, 20, 6))
        time.sleep(2)
        out.append(run_loop('w01_default_mac_quiet_20s', w01_cmd, 20, 6))
        time.sleep(2)
        out.append(run_loop('tcp_any_wake_adb_at_10s', tcp_any_cmd, 24, 6, 'adb', 10))
    finally:
        u2 = pick_usb()
        if u2:
            root(u2, 'iw phy phy0 wowlan disable; echo 0 > /sys/class/rtc/rtc0/wakealarm')
    (OUT / 'w01_loop_compare.json').write_text(json.dumps(out, indent=2), encoding='utf-8')
