import subprocess, time, secrets, shlex, re, socket, json
from pathlib import Path

ADB = r'E:\android-sdk\platform-tools\adb.exe'
OUT = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
SERIAL = '<DEVICE_SERIAL>'

def adb(*args, timeout=15):
    p = subprocess.run([ADB, *args], capture_output=True, timeout=timeout)
    return p.returncode, p.stdout.decode('utf-8', 'replace').replace('\r', '').strip(), p.stderr.decode('utf-8', 'replace').replace('\r', '').strip()

def rows():
    _, out, _ = adb('devices', '-l', timeout=8)
    return re.findall(r'^(\S+)\s+(\S+)[^\n]*\btransport_id:(\d+)', out, re.M)

def pick_pair():
    r = rows()
    u = [t for s, st, t in r if st == 'device' and s == SERIAL]
    w = [(s, t) for s, st, t in r if st == 'device' and ':' in s]
    assert len(u) == 1 and len(w) == 1, r
    return u[0], w[0][1], w[0][0]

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
    try:
        rc, out, err = adb('-t', str(t), 'shell', 'printf ' + tok, timeout=sec)
        return dict(ok=(rc == 0 and out == tok), rc=rc, err=err[:80], elapsed=round(time.monotonic()-t0, 3))
    except subprocess.TimeoutExpired:
        return dict(ok=False, err='TIMEOUT', elapsed=round(time.monotonic()-t0, 3))

def run_test(name, rtc_sec, max_iters, kind, probe_at):
    u, w, ep = pick_pair()
    ip, port = ep.split(':')
    root(u, 'echo 0 > /sys/class/rtc/rtc0/wakealarm; rm -f /data/local/tmp/w2.log')
    # Ensure screen asleep & quiet
    if root(u, "dumpsys power | sed -n 's/^  mWakefulness=//p' | head -1") != 'Asleep':
        root(u, 'input keyevent 223')
        time.sleep(1.5)
    assert root(u, "dumpsys power | sed -n 's/^  mWakefulness=//p' | head -1") == 'Asleep'
    pre_wow = root(u, 'iw phy phy0 wowlan show')
    pre_port = root(u, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1")
    pre_adbd = root(u, 'pidof adbd')
    pre_fw = int(root(u, "dmesg|grep -c 'mhi0: Requested to power ON' || true"))
    pre_deauth = int(root(u, "dmesg|grep -c 'wlan0: deauthenticating' || true"))
    pre_assoc = int(root(u, "dmesg|grep -c 'wlan0: associated' || true"))
    pre_err = int(root(u, "dmesg|grep -ciE 'ath11k.*(failed|timed out|timeout|RDDM|crash|WARN)' || true"))
    pre_succ = int(root(u, "cat /sys/power/suspend_stats/success"))
    assert nonce(w, 5)['ok']

    shell = f"""set -eu
exec </dev/null >/data/local/tmp/w2.log 2>&1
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
  echo "ITER=$i ENTER $(cat /proc/uptime)"
  echo mem > /sys/power/state || echo "MEM_ERR=$?"
  dur=$(cat /sys/kernel/wakeup_reasons/last_suspend_time)
  rsn=$(cat /sys/kernel/wakeup_reasons/last_resume_reason | head -1)
  echo "ITER=$i EXIT dur=[$dur] rsn=[$rsn] $(cat /proc/uptime)"
  case "$rsn" in
    *rtc_alarm*) break ;;
  esac
  i=$((i + 1))
done
"""
    cmd = 'nohup setsid sh -c ' + shlex.quote(shell) + ' </dev/null >/dev/null 2>&1 &'
    print(f'\n=== W02+V12 {name} kind={kind}@{probe_at}s rtc={rtc_sec}s max_iters={max_iters} ===', flush=True)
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
        if gone and kind != 'none' and ev is None and el >= probe_at:
            trig = round(el, 3)
            t0 = time.monotonic()
            if kind == 'syn':
                try:
                    with socket.create_connection((ip, int(port)), timeout=5) as s:
                        ev = dict(ok=True, elapsed=round(time.monotonic()-t0, 3))
                except Exception as e:
                    ev = dict(ok=False, err=str(e), elapsed=round(time.monotonic()-t0, 3))
            elif kind == 'adb':
                ev = nonce(w, 6)
            print(f'SENT {kind} at t={trig}s -> {ev}', flush=True)
        time.sleep(0.15)
    assert u2, 'USB did not return!'
    log = root(u2, 'cat /data/local/tmp/w2.log; rm -f /data/local/tmp/w2.log')
    post_port = root(u2, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1")
    post_adbd = root(u2, 'pidof adbd')
    post_fw = int(root(u2, "dmesg|grep -c 'mhi0: Requested to power ON' || true"))
    post_deauth = int(root(u2, "dmesg|grep -c 'wlan0: deauthenticating' || true"))
    post_assoc = int(root(u2, "dmesg|grep -c 'wlan0: associated' || true"))
    post_err = int(root(u2, "dmesg|grep -ciE 'ath11k.*(failed|timed out|timeout|RDDM|crash|WARN)' || true"))
    post_succ = int(root(u2, "cat /sys/power/suspend_stats/success"))
    tls_after = nonce(w, 4)
    print(log, flush=True)
    res = dict(name=name, kind=kind, usbAt=usb_at, triggerAt=trig, event=ev,
               success_delta=post_succ-pre_succ, fw_delta=post_fw-pre_fw,
               deauth_delta=post_deauth-pre_deauth, assoc_delta=post_assoc-pre_assoc,
               ath_err_delta=post_err-pre_err, same_adbd=pre_adbd==post_adbd,
               same_port=pre_port==post_port, tls_after=tls_after, log=log.splitlines(),
               wow=pre_wow.replace('\n', ' | '))
    print('SUMMARY:', {k: v for k, v in res.items() if k not in ('log', 'wow')}, flush=True)
    return res

if __name__ == '__main__':
    u, _, _ = pick_pair()
    # clean stale offline entries
    for ep in ('<LAN_IP>:39969', '<LAN_IP>:36043', '<LAN_IP>:39201'):
        adb('disconnect', ep)
    # set vol=1 and screen off
    root(u, 'cmd media_session volume --set 1 --stream 3 2>/dev/null || true; input keyevent 223')
    time.sleep(1.5)
    out = []
    out.append(run_test('quiet_25s', 25, 6, 'none', 0))
    time.sleep(2)
    out.append(run_test('adb_wake_4s', 20, 4, 'adb', 4.0))
    time.sleep(2)
    out.append(run_test('syn_wake_8s', 22, 4, 'syn', 8.0))
    # post-wake DNS/HTTPS + ath11k error check
    u2, _, _ = pick_pair()
    net = root(u2, "ping -c 1 -W 3 <LAN_IP> | tail -2; curl -sS -o /dev/null -w 'HTTP=%{http_code} TIME=%{time_total}\\n' --max-time 8 https://www.gstatic.com/generate_204 2>&1 || true; dmesg | grep -iE 'ath11k.*(failed|pattern|wow|WARN|error)' | tail -15 || true; echo WAKEUP_FILE=$(cat /sys/class/net/wlan0/device/power/wakeup); echo VOL=$(cmd media_session volume --get --stream 3 2>/dev/null | grep 'volume is' || true)")
    print('\n=== POST-WAKE CHECK ===\n' + net)
    (OUT / 'w02_v12_verify.json').write_text(json.dumps(dict(tests=out, post=net), indent=2), encoding='utf-8')
