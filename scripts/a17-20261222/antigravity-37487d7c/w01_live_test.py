import subprocess, sys, json, time, secrets, shlex, ipaddress, re, socket
from pathlib import Path

ADB = r'E:\android-sdk\platform-tools\adb.exe'
OUT = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
SERIAL = '<DEVICE_SERIAL>'

def adb(*args, timeout=20):
    p = subprocess.run([ADB, *args], capture_output=True, timeout=timeout)
    out = p.stdout.decode('utf-8', 'replace').replace('\r', '').strip()
    err = p.stderr.decode('utf-8', 'replace').replace('\r', '').strip()
    return p.returncode, out, err

def rows():
    rc, out, _ = adb('devices', '-l', timeout=10)
    if rc != 0:
        raise RuntimeError('adb devices failed')
    return re.findall(r'^(\S+)\s+(\S+)[^\n]*\btransport_id:(\d+)', out, re.M)

def pick_pair():
    r = rows()
    u = [(s, t) for s, st, t in r if st == 'device' and s == SERIAL]
    w = [(s, t) for s, st, t in r if st == 'device' and ':' in s]
    if len(u) != 1 or len(w) != 1:
        raise RuntimeError(f'expected USB+TLS pair, got {r}')
    return u[0][1], w[0][1], w[0][0]

def pick_usb():
    r = rows()
    u = [(s, t) for s, st, t in r if st == 'device' and s == SERIAL]
    return u[0][1] if len(u) == 1 else None

def sh(t, cmd, timeout=15):
    rc, out, err = adb('-t', str(t), 'shell', cmd, timeout=timeout)
    if rc != 0:
        raise RuntimeError(f'sh rc={rc} err={err} out={out}')
    return out

def root(t, cmd, timeout=15):
    p = subprocess.run([ADB, '-t', str(t), 'shell', 'su 0 sh'], input=cmd.replace('\r\n', '\n').encode('utf-8'),
                       capture_output=True, timeout=timeout)
    out = p.stdout.decode('utf-8', 'replace').replace('\r', '').strip()
    err = p.stderr.decode('utf-8', 'replace').replace('\r', '').strip()
    if p.returncode != 0:
        raise RuntimeError(f'root rc={p.returncode} err={err} out={out}')
    return out

def snap(t):
    cmd = r"""
set +e
echo uptime=$(cut -d" " -f1 /proc/uptime)
echo screen=$(dumpsys power|sed -n 's/^  mWakefulness=//p'|head -1)
echo mem=$(cat /sys/power/mem_sleep)
echo success=$(cat /sys/power/suspend_stats/success)
echo fail=$(cat /sys/power/suspend_stats/fail)
echo reason=$(cat /sys/kernel/wakeup_reasons/last_resume_reason|head -3|tr '\n' ';')
echo duration=$(cat /sys/kernel/wakeup_reasons/last_suspend_time)
echo rtc=$(cat /sys/class/rtc/rtc0/wakealarm)
echo usb=$(cat /sys/class/udc/a600000.usb/state)
echo level=$(cat /sys/class/power_supply/mm8013/capacity)
echo volt=$(cat /sys/class/power_supply/mm8013/voltage_now)
echo temp=$(cat /sys/class/power_supply/mm8013/temp)
echo wake=$(cat /sys/class/net/wlan0/device/power/wakeup)
echo wow=$(iw phy phy0 wowlan show|grep -ci enabled)
echo "wow_line=$(iw phy phy0 wowlan show|tr '\n' '|')"
echo changes=$(cat /sys/class/net/wlan0/carrier_changes)
echo link=$(cat /sys/class/net/wlan0/operstate)
echo addr=$(ip -o -4 addr show wlan0 scope global|wc -l)
echo route=$(ip -4 route show table wlan0|grep -c '^default')
echo deauth=$(dmesg |grep -c 'wlan0: deauthenticating')
echo assoc=$(dmesg |grep -c 'wlan0: associated')
echo fw=$(dmesg|grep -c 'mhi0: Requested to power ON')
echo err=$(dmesg|grep -ciE 'ath11k.*(failed|timed out|timeout|RDDM|crash|WARN)')
echo pme=$(awk '/PCIe PME/{for(i=2;i<=9;i++)s+=$i}END{print s+0}' /proc/interrupts)
echo tls_port=$(dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1)
echo ip=$(ip -o -4 addr show wlan0 scope global | awk '{print $4}' | cut -d/ -f1)
echo adbd=$(pidof adbd)
echo supp=$(pidof wpa_supplicant)
echo power_off=$(cat /sys/module/tb371fc_smb1396_pps/parameters/enable)
echo last_dev=$(cat /sys/power/suspend_stats/last_failed_dev)
echo last_step=$(cat /sys/power/suspend_stats/last_failed_step)
echo rx_pkts=$(cat /sys/class/net/wlan0/statistics/rx_packets)
echo tx_pkts=$(cat /sys/class/net/wlan0/statistics/tx_packets)
echo rx_bytes=$(cat /sys/class/net/wlan0/statistics/rx_bytes)
exit 0
"""
    txt = root(t, cmd, 15)
    return dict(x.split('=', 1) for x in txt.splitlines() if '=' in x)

def traces(t):
    txt = root(t, r"""dmesg | grep -E 'PM: suspend (entry|exit)|PM: pm_system_irq_wakeup|Resume caused by IRQ|PM: (Some devices|failed)|ath11k[^ ]* .* (failed|wow|WoW|suspend|fw_version)|mhi0: Requested to power ON|wlan0: (deauthenticating|associated)|Abort:|dpm_run_callback|failed to suspend' | tail -25 || true""", 10)
    return [re.sub(r'((?:[0-9a-fA-F]{2}:){5})[0-9a-fA-F]{2}', '[radio]', a)[:180] for a in txt.splitlines()]

def nonce(t, sec=5):
    tok = secrets.token_hex(5)
    t0 = time.monotonic()
    try:
        s = sh(t, 'printf ' + tok, timeout=sec)
        return dict(ok=(s == tok), elapsed=round(time.monotonic() - t0, 3))
    except Exception as e:
        return dict(ok=False, error=type(e).__name__, msg=str(e)[:120], elapsed=round(time.monotonic() - t0, 3))

def delta(a, b):
    return {k: [a.get(k), v] for k, v in b.items() if a.get(k) != v}

def run_trial(mode, sec, probe, delay, auto=True, settle=0):
    u, w, ep = pick_pair()
    if mode == 'enable':
        root(u, 'iw phy phy0 wowlan enable disconnect gtk-rekey-failure')
    elif mode == 'enable_tcp':
        mac = root(u, 'cat /sys/class/net/wlan0/address').strip().lower()
        assert re.fullmatch(r'([0-9a-f]{2}:){5}[0-9a-f]{2}', mac), mac
        def make_pat(flag_hex):
            # 0..5 dst MAC, 6..11 src MAC, 12..13 ethertype 08:00, 14 45, 15..22 -, 23 06, 24..46 -, 47 flags
            b = mac.split(':') + ['-']*6 + ['08', '00', '45'] + ['-']*8 + ['06'] + ['-']*23 + [flag_hex]
            assert len(b) == 48, len(b)
            return '0+' + ':'.join(b)
        p_psh = make_pat('18')
        p_syn = make_pat('02')
        root(u, f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns {p_psh} {p_syn}')
    elif mode == 'enable_tcp_port':
        mac = root(u, 'cat /sys/class/net/wlan0/address').strip().lower()
        port = int(root(u, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1"))
        hi, lo = f'{(port>>8)&0xff:02x}', f'{port&0xff:02x}'
        b = mac.split(':') + ['-']*6 + ['08', '00', '45'] + ['-']*8 + ['06'] + ['-']*12 + [hi, lo] + ['-']*9 + ['18']
        assert len(b) == 48, len(b)
        p1 = '0+' + ':'.join(b)
        b2 = mac.split(':') + ['-']*6 + ['08', '00', '45'] + ['-']*8 + ['06'] + ['-']*12 + [hi, lo] + ['-']*9 + ['02']
        p2 = '0+' + ':'.join(b2)
        root(u, f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns {p1} {p2}')
    elif mode == 'enable_impossible':
        root(u, 'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns 14+de:ad:be:ef:ca:fe:ba:be')
    elif mode == 'enable_syn_only':
        mac = root(u, 'cat /sys/class/net/wlan0/address').strip().lower()
        b = mac.split(':') + ['-']*6 + ['08', '00', '45'] + ['-']*8 + ['06'] + ['-']*23 + ['02']
        assert len(b) == 48, len(b)
        root(u, f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns 0+{":".join(b)}')
    elif mode == 'enable_tcp14_port':
        port = int(root(u, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1"))
        hi, lo = f'{(port>>8)&0xff:02x}', f'{port&0xff:02x}'
        # offset 14: 14=45, 15..22=-, 23=06, 24..35=-, 36..37=port, 38..46=-, 47=flags (len 34)
        def pat14(flag_hex):
            b = ['45'] + ['-']*8 + ['06'] + ['-']*12 + [hi, lo] + ['-']*9 + [flag_hex]
            assert len(b) == 34, len(b)
            return '14+' + ':'.join(b)
        root(u, f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns {pat14("18")} {pat14("02")}')
    elif mode == 'enable_tcp14_ff':
        port = int(root(u, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1"))
        hi, lo = f'{(port>>8)&0xff:02x}', f'{port&0xff:02x}'
        b = ['45'] + ['-']*8 + ['06'] + ['-']*12 + [hi, lo] + ['-']*9 + ['ff']
        root(u, f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns 14+{":".join(b)}')
    elif mode == 'enable_tcp14_psh_only':
        port = int(root(u, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1"))
        hi, lo = f'{(port>>8)&0xff:02x}', f'{port&0xff:02x}'
        b = ['45'] + ['-']*8 + ['06'] + ['-']*12 + [hi, lo] + ['-']*9 + ['18']
        root(u, f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns 14+{":".join(b)}')
    elif mode == 'enable_tcp14_port_only':
        port = int(root(u, "dumpsys adb|sed -n 's/^ *tls_port=//p'|head -1"))
        hi, lo = f'{(port>>8)&0xff:02x}', f'{port&0xff:02x}'
        b = ['45'] + ['-']*8 + ['06'] + ['-']*12 + [hi, lo]
        root(u, f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns 14+{":".join(b)}')
    elif mode == 'enable_tcp14':
        def pat14(flag_hex):
            b = ['45'] + ['-']*8 + ['06'] + ['-']*23 + [flag_hex]
            assert len(b) == 34, len(b)
            return '14+' + ':'.join(b)
        root(u, f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns {pat14("18")} {pat14("02")}')
    elif mode == 'enable_tcp14_dstip':
        ip = root(u, "ip -o -4 addr show wlan0 scope global | awk '{print $4}' | cut -d/ -f1").strip()
        ip_hex = [f'{int(x):02x}' for x in ip.split('.')]
        # 14=45, 15..22=-, 23=06, 24..29=-, 30..33=dstip, 34..46=-, 47=flags
        def pat14(flag_hex):
            b = ['45'] + ['-']*8 + ['06'] + ['-']*6 + ip_hex + ['-']*13 + [flag_hex]
            assert len(b) == 34, len(b)
            return '14+' + ':'.join(b)
        root(u, f'iw phy phy0 wowlan enable disconnect gtk-rekey-failure patterns {pat14("18")} {pat14("02")}')
    elif mode == 'disable':
        root(u, 'iw phy phy0 wowlan disable')
    elif mode == 'keep':
        pass
    else:
        raise ValueError(mode)

    before = snap(u)
    assert before['screen'] == 'Asleep', before['screen']
    assert before['usb'] == 'configured', before['usb']
    assert before['power_off'] == 'N', before['power_off']
    assert before['link'] == 'up', before['link']
    if before['rtc']:
        root(u, 'echo 0 > /sys/class/rtc/rtc0/wakealarm')
        before['rtc'] = ''
    root(u, 'echo 2 > /sys/module/ath11k/parameters/debug_mask')
    if mode != 'keep':
        pass
    base_tls = nonce(w, 5)
    assert base_tls['ok'], base_tls
    ip = before['ip']
    assert ipaddress.ip_address(ip).is_private
    dp = root(u, 'cat /sys/class/drm/card*-DP-*/status')
    assert dp == 'disconnected', dp

    print(f'=== TRIAL mode={mode} probe={probe} delay={delay}s rtc={sec}s auto={auto} wow={before["wow"]} wake={before["wake"]} rx={before["rx_pkts"]} ===', flush=True)
    # wait 2s if auto so prior adb response settles
    if auto:
        time.sleep(2.0)

    shell = r"""set -eu
trap '' HUP PIPE
exec </dev/null >/dev/null 2>&1
u=/sys/class/udc/a600000.usb/soft_connect
test "$(cat /sys/class/udc/a600000.usb/state)" = configured
test "$(cat /sys/class/drm/card*-DP-*/status)" = disconnected
test -z "$(cat /sys/class/rtc/rtc0/wakealarm)"
rtcwake -u -d /dev/rtc0 -m no -s LIMIT
alarm=$(cat /sys/class/rtc/rtc0/wakealarm)
test -n "$alarm"
restore(){
  trap - EXIT
  echo connect > "$u"
  if test "$(cat /sys/class/rtc/rtc0/wakealarm)" = "$alarm"; then echo 0 > /sys/class/rtc/rtc0/wakealarm; fi
}
trap restore EXIT
echo disconnect > "$u"
SETTLE_CMD
SLEEP_ACTION
""".replace('LIMIT', str(sec)).replace('SETTLE_CMD', f'sleep {settle}' if settle > 0 else ':').replace('SLEEP_ACTION', 'sleep 1' if auto else 'echo mem > /sys/power/state')

    cmd = 'nohup setsid sh -c ' + shlex.quote(shell) + ' </dev/null >/dev/null 2>&1 &'
    start = time.monotonic()
    p = subprocess.Popen([ADB, '-t', str(u), 'shell', 'su 0 sh -c ' + shlex.quote(cmd)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    gone = False
    event = None
    trigger_at = None
    usb_at = None
    u2 = None
    while time.monotonic() - start < sec + 60:
        elapsed = time.monotonic() - start
        u2 = pick_usb()
        if not u2:
            gone = True
        if gone and u2:
            usb_at = round(elapsed, 3)
            break
        if not gone and p.poll() is not None and elapsed > 2.5:
            print(f'EARLY_EXIT rc={p.returncode} elapsed={elapsed:.3f}', flush=True)
            break
        if gone and probe != 'none' and event is None and elapsed >= delay:
            trigger_at = round(elapsed, 3)
            if probe == 'adb':
                event = nonce(w, min(sec - delay + 5, 10))
            elif probe == 'ping':
                t0 = time.monotonic()
                r = subprocess.run(['ping.exe', '-4', '-n', '1', '-w', '4500', ip], capture_output=True, timeout=7)
                event = dict(ok=(r.returncode == 0 and b'TTL=' in r.stdout.upper()), elapsed=round(time.monotonic() - t0, 3))
            elif probe == 'udp':
                t0 = time.monotonic()
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                    n = s.sendto(secrets.token_bytes(16), (ip, 45678))
                event = dict(bytes=n, elapsed=round(time.monotonic() - t0, 3))
            print(f'SENT probe={probe} at={trigger_at}s result={event}', flush=True)
        time.sleep(0.2 if elapsed < 6 or elapsed >= delay else min(0.6, delay - elapsed))

    if p.poll() is None:
        try: p.wait(timeout=2)
        except subprocess.TimeoutExpired: p.terminate()

    assert u2, 'USB did not return!'
    after = snap(u2)
    tr = traces(u2)
    wmi_wow = root(u2, "dmesg | grep -iE 'wow|WOW_REASON|add pattern|wakeup host|wakeup event' | tail -30 || true", 10)
    root(u2, 'echo 0 > /sys/module/ath11k/parameters/debug_mask')
    print('WMI_WOW_LOG:\n' + wmi_wow, flush=True)
    tls_after = nonce(w, 4)
    rec = dict(
        mode=mode, probe=probe, delay=delay, rtc=sec, auto=auto,
        usbDetached=gone, usbAt=usb_at, triggerAt=trigger_at, event=event,
        before=before, after=after, delta=delta(before, after),
        sameAdbd=(before['adbd'] == after['adbd']),
        sameIp=(before['ip'] == after['ip']),
        samePort=(before['tls_port'] == after['tls_port']),
        originalTlsAfter=tls_after,
        trace=tr
    )
    fname = OUT / f'w01_trial_{probe}_{int(time.time())}.json'
    fname.write_text(json.dumps(rec, indent=2), encoding='utf-8')
    print(f'SAVED {fname.name}')
    print('USB_DETACHED:', gone, 'USB_AT:', usb_at, 'DURATION:', after['duration'], 'REASON:', after['reason'])
    print('DELTA:', {k: v for k, v in rec['delta'].items() if k != 'wow_line'})
    print('SAME:', dict(adbd=rec['sameAdbd'], ip=rec['sameIp'], port=rec['samePort']), 'TLS_AFTER:', tls_after)
    print('TRACE_TAIL:')
    for l in tr[-10:]:
        print('  ', l)
    return rec

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'disable':
        u = pick_usb()
        root(u, 'iw phy phy0 wowlan disable')
        print(root(u, 'iw phy phy0 wowlan show'))
    elif cmd == 'trial':
        mode, sec, probe, delay, auto = sys.argv[2], int(sys.argv[3]), sys.argv[4], float(sys.argv[5]), sys.argv[6] == '1'
        settle = int(sys.argv[7]) if len(sys.argv) > 7 else 0
        run_trial(mode, sec, probe, delay, auto, settle)
    else:
        raise ValueError(cmd)
