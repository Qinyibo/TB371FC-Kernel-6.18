import subprocess, time, secrets, shlex, re, socket

ADB = r'E:\android-sdk\platform-tools\adb.exe'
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
        return dict(ok=(rc == 0 and out == tok), rc=rc, out=out[:40], err=err[:80], elapsed=round(time.monotonic()-t0, 3))
    except subprocess.TimeoutExpired:
        return dict(ok=False, err='TIMEOUT', elapsed=round(time.monotonic()-t0, 3))

def run_test(name, wow_cmd, rtc_sec, kind, probe_at):
    u, w, ep = pick_pair()
    ip, port = ep.split(':')
    root(u, 'echo 0 > /sys/class/rtc/rtc0/wakealarm; rm -f /data/local/tmp/t6.log')
    root(u, wow_cmd)
    pre_port = root(u, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1")
    pre_adbd = root(u, 'pidof adbd')
    pre_fw = int(root(u, "dmesg|grep -c 'mhi0: Requested to power ON' || true"))
    pre_deauth = int(root(u, "dmesg|grep -c 'wlan0: deauthenticating' || true"))
    assert nonce(w, 5)['ok']

    shell = f"""set -eu
exec </dev/null >/data/local/tmp/t6.log 2>&1
u=/sys/class/udc/a600000.usb/soft_connect
rtcwake -u -d /dev/rtc0 -m no -s {rtc_sec}
alarm=$(cat /sys/class/rtc/rtc0/wakealarm)
restore(){{
  trap - EXIT
  echo connect > "$u"
  if test "$(cat /sys/class/rtc/rtc0/wakealarm)" = "$alarm"; then echo 0 > /sys/class/rtc/rtc0/wakealarm; fi
}}
trap restore EXIT
echo disconnect > "$u"
echo "ENTER $(cat /proc/uptime)"
echo mem > /sys/power/state || echo "MEM_ERR=$?"
dur=$(cat /sys/kernel/wakeup_reasons/last_suspend_time)
rsn=$(cat /sys/kernel/wakeup_reasons/last_resume_reason | head -1)
echo "EXIT dur=[$dur] rsn=[$rsn] $(cat /proc/uptime)"
"""
    cmd = 'nohup setsid sh -c ' + shlex.quote(shell) + ' </dev/null >/dev/null 2>&1 &'
    print(f'\n=== PROOF {name} kind={kind}@{probe_at}s rtc={rtc_sec}s ===', flush=True)
    start = time.monotonic()
    subprocess.Popen([ADB, '-t', str(u), 'shell', 'su 0 sh -c ' + shlex.quote(cmd)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    gone = False
    ev = None
    trig = None
    usb_at = None
    u2 = None
    while time.monotonic() - start < rtc_sec + 35:
        el = time.monotonic() - start
        u2 = pick_usb()
        if not u2:
            gone = True
        if gone and u2:
            usb_at = round(el, 3)
            break
        if gone and ev is None and el >= probe_at:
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
    log = root(u2, 'cat /data/local/tmp/t6.log; rm -f /data/local/tmp/t6.log')
    post_port = root(u2, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1")
    post_adbd = root(u2, 'pidof adbd')
    post_fw = int(root(u2, "dmesg|grep -c 'mhi0: Requested to power ON' || true"))
    post_deauth = int(root(u2, "dmesg|grep -c 'wlan0: deauthenticating' || true"))
    tls_after = nonce(w, 4)
    print(log)
    print(dict(usbAt=usb_at, triggerAt=trig, event=ev, fw_delta=post_fw-pre_fw,
               deauth_delta=post_deauth-pre_deauth, same_adbd=pre_adbd==post_adbd,
               same_port=pre_port==post_port, tls_after=tls_after))

if __name__ == '__main__':
    u, _, ep = pick_pair()
    port = int(ep.split(':')[1])
    hi, lo = f'{(port>>8)&0xff:02x}', f'{port&0xff:02x}'
    b_syn = ['45'] + ['-']*8 + ['06'] + ['-']*12 + [hi, lo] + ['-']*9 + ['02']
    b_psh = ['45'] + ['-']*8 + ['06'] + ['-']*12 + [hi, lo] + ['-']*9 + ['18']
    syn_only = f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns 14+{":".join(b_syn)}'
    psh_only = f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns 14+{":".join(b_psh)}'
    try:
        run_test('syn_only_at_8s', syn_only, 22, 'syn', 8.0)
        time.sleep(2)
        run_test('psh_only_at_3s', psh_only, 18, 'adb', 3.0)
    finally:
        u2 = pick_usb()
        if u2:
            root(u2, 'iw phy phy0 wowlan disable; echo 0 > /sys/class/rtc/rtc0/wakealarm')
