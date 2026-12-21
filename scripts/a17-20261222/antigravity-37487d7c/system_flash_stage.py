"""Single-variable system_a TWRP flash & full verification for TB371FC (MEDIA32 -> MEDIA32-HDR10P)."""
import os
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import (
    TARGETS as BOOTS, ROOT, PROOF, VPATH, BPATH, SPATH, VKL, HWL, CFG, VK3, MEDIA,
    log, write, check, root, sh, js, local, trusted, gpt, power, kernel_id, Pair, sha,
)
from install7 import exclusive, rows, fastboot, fbgate, run, tw_find, reconnect, adb, FB, utc
from vendor_flash_stage import VENDORS, stage_owner

SYS_DIR = ROOT / 'system-media32-hdr10p'
SYS_DIR2 = ROOT / 'system-media32-hdr10p2'
SYS_DIR3 = ROOT / 'system-media32-hdr10p2-sf10'
SF_DIR = ROOT / 'sys-hdr10p'
SF_DIR3 = ROOT / 'sys-s03-s04'
MEDIA32_SF_SHA = 'a5a6067f87734b40920c08bfd812ea871b9e82020cb9a0998d24f4a9523e4668'
MEDIA32_GUI_SHA = '91614905458fd19a5175a312e7ec478c3b99b186a9822a444eb678e40a206798'

def load_systems():
    out = {'MEDIA32': MEDIA}
    for label, d in [('MEDIA32-HDR10P', SYS_DIR), ('MEDIA32-HDR10P2', SYS_DIR2), ('MEDIA32-HDR10P2-SF10', SYS_DIR3)]:
        sf = d / 'SHA256SUMS'
        if sf.exists():
            h, name = sf.read_text(encoding='utf8').strip().split()
            f = d / name
            if f.exists():
                out[label] = (f, f.stat().st_size, h)
    return out

def expected_gui_sha(sys_label):
    if sys_label in ('MEDIA32', 'MEDIA32-HDR10P'):
        return MEDIA32_GUI_SHA
    return sha((SF_DIR / 'libgui.so').read_bytes())

def expected_sf_sha(sys_label):
    if sys_label == 'MEDIA32':
        return MEDIA32_SF_SHA
    if sys_label == 'MEDIA32-HDR10P2-SF10':
        return (SF_DIR3 / 'SF.SHA256SUMS').read_text(encoding='utf8').strip().split()[0]
    sf = SF_DIR / 'SHA256SUMS'
    for line in sf.read_text(encoding='utf8').splitlines():
        h, p = line.strip().split()
        if Path(p).name == 'surfaceflinger':
            return h
    raise RuntimeError('surfaceflinger hash missing in ' + str(sf))

SYSTEMS = load_systems()

def verify_parts_sys(t, boot_label, vendor_label, sys_label, android=True):
    for path, item in [(BPATH, BOOTS[boot_label][:3]), (VPATH, VENDORS[vendor_label][:3]), (SPATH, SYSTEMS[sys_label])]:
        _, n, h = item
        out = (root if android else sh)(
            t, 'set -o pipefail; dd if=' + path + ' bs=4096 count=' + str(n // 4096) + ' 2>/dev/null | sha256sum', 120
        )
        check(out.split()[0] == h, f'wrong readback {path}: got {out.split()[0]} want {h}')
        log('verified', path, n, h)

def prepare_system(t, item):
    f, n, h = item
    local(item)
    check(n % 4096 == 0 and 0 < n <= 1330266112, f'unexpected system_a size {n}')
    base = '/tmp/tbsys-' + h[:12]
    sh(t, 'set -e; mkdir -p ' + base + '; test ! -L ' + base + '; chmod 700 ' + base)
    avail_kb = int(sh(t, "df -k /tmp | tail -n 1 | awk '{print $4}'"))
    have_kb = int(sh(t, f"du -sk {base} | awk '{{print $1}}'"))
    need_kb = (n * 2) // 1024 + 65536
    check(avail_kb + have_kb > need_kb, f'tmpfs free+have {avail_kb}+{have_kb} KiB <= need {need_kb} KiB')
    log('tmpfs free KiB', avail_kb, 'have', have_kb, 'need', need_kb)
    chunk_sz = 32 * 1024 * 1024
    names = []
    dst = base + '/system.img'
    # Resume fast if full image already staged and verified
    cur = sh(t, f'if test -f {dst}; then sha256sum {dst}; else echo pending; fi').split()[0]
    if cur == h:
        log('full tmpfs system.img already verified', n, h)
        return dst
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp, f.open('rb') as src:
        while b := src.read(chunk_sz):
            name = 'piece%02d' % len(names)
            path = base + '/' + name
            digest = sha(b)
            present = sh(t, f'if test -f {path}; then sha256sum {path}; else echo pending; fi').split()[0]
            if present != digest:
                pfile = Path(tmp) / name
                pfile.write_bytes(b)
                adb('-t', t, 'push', pfile, path, timeout=90)
            check(sh(t, 'sha256sum ' + path).split()[0] == digest, f'chunk {name} verify')
            if (len(names) + 1) % 8 == 0 or len(b) < chunk_sz:
                log('verified tmpfs chunk', len(names) + 1, len(b), digest[:12])
            names.append(path)
    sh(t, 'set -e; cat ' + ' '.join(names) + ' > ' + dst + '; rm -f ' + ' '.join(names))
    check(sh(t, 'stat -c %s ' + dst) == str(n) and sh(t, 'sha256sum ' + dst).split()[0] == h, 'tmpfs complete hash')
    log('verified full tmpfs system.img', n, h)
    return dst

def tw_state_sys(t, boot_label, vendor_label, sys_label):
    check(tw_find() == t and trusted(adb('-t', t, 'get-serialno')) and adb('-t', t, 'get-state') == 'recovery', 'TWRP changed')
    def read(cmd): return sh(t, 'set -e; ' + cmd)
    ident = read('getprop ro.product.device;getprop ro.product.board;getprop ro.twrp.version;getprop ro.boot.slot_suffix;getprop ro.boot.verifiedbootstate').splitlines()
    check(ident == ['TB371FC', 'spinel', '3.7.1_12-0', '_a', 'orange'], 'TWRP model/slot')
    flags = read('cat /sys/class/typec/port0/data_role /sys/class/typec/port0/power_role /sys/class/typec/port0-partner/accessory_mode').split()
    check(flags == ['host', '[device]', 'source', '[sink]', 'none'], 'TWRP USB role')
    bat = read('cat /sys/class/power_supply/battery/temp /sys/class/power_supply/battery/capacity /sys/class/power_supply/battery/voltage_now /sys/class/power_supply/battery/status').split()
    check(100 <= int(bat[0]) <= 400 and 10 <= int(bat[1]) <= 100 and 3650000 <= int(bat[2]) <= 4490000 and bat[3] in ('Charging', 'Full'), 'TWRP power')
    log('TWRP', ident, flags, bat)
    geom = read('blockdev --getsize64 ' + BPATH + ';blockdev --getsize64 ' + VPATH + ';blockdev --getsize64 ' + SPATH + ';blockdev --getro ' + SPATH).split()
    check(geom == ['100663296', '580661248', '1330266112', '0'], f'geom {geom}')
    dm = read('readlink -f ' + SPATH).split('/')[-1]
    check(re.fullmatch('dm-[0-9]+', dm) and read('cat /sys/block/' + dm + '/dm/name') == 'system_a', f'dm {dm}')
    info = read('cat /proc/self/mountinfo').splitlines()
    dn = read('cat /sys/block/' + dm + '/dev')
    check(all(s.split()[2] != dn and s.split()[4] not in ('/system', '/system_root') for s in info), 'system in use')
    check(any(s.split()[4] == '/tmp' and ' - tmpfs ' in s for s in info), 'tmpfs missing')
    check(not read('ls -A /sys/block/' + dm + '/holders'), 'dm busy')
    check(not re.search(r'^(fastbootd|dd|sideload|flash_image|updater|fsck.*|mkfs.*|tar)$', read('ps -A -o NAME'), re.M), 'other op')
    gpt(t, False)
    verify_parts_sys(t, boot_label, vendor_label, sys_label, False)

def verify_android_sys(boot_label, vendor_label, sys_label):
    stage_owner()
    item_b = BOOTS[boot_label]
    item_v = VENDORS[vendor_label]
    sf_sha = expected_sf_sha(sys_label)
    d = Pair(); t = d.u
    check(trusted(d.tag[1]), 'wrong unit')
    d.verify()
    status = root(t, 'bootctl get-current-slot;bootctl get-active-boot-slot;bootctl is-slot-marked-successful 0;bootctl is-slot-bootable 0;getprop ro.boot.verifiedbootstate;getprop sys.boot_completed;getprop ro.build.id;uname -r;blockdev --getsize64 ' + BPATH + ';blockdev --getsize64 ' + VPATH + ';blockdev --getsize64 ' + SPATH).splitlines()
    check(status == ['0','0','1','1','orange','1','CP4A.261205.010','6.18.65-tb371fc-android16-firststage','100663296','580661248','1330266112'], f'slot/OS/size {status}')
    gpt(t, True); power(t)
    check(root(t, 'zcat /proc/config.gz|sha256sum').split()[0] == CFG, 'config')
    check(kernel_id(t) == item_b[3], 'kernel ID')
    ids = js(ROOT / 'gc/live.json')['runningModules']
    for k, v in ids.items():
        check(''.join(root(t, 'od -An -tx1 -j16 /sys/module/' + k + '/notes/.note.gnu.build-id').split()) == v, 'mod ' + k)
    hashes = {
        VKL: VK3,
        HWL: item_v[3],
        '/system/bin/surfaceflinger': sf_sha,
        '/system/lib64/libgui.so': expected_gui_sha(sys_label),
        '/vendor/bin/hw/android.hardware.camera.provider-service.tb371fc': 'ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4',
        '/vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc': 'fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79',
    }
    for line in root(t, 'sha256sum ' + ' '.join(hashes)).splitlines():
        h, name = line.split()
        check(hashes.pop(name) == h, f'component {name} got {h}')
    check(not hashes, 'missing files ' + repr(hashes))
    verify_parts_sys(t, boot_label, vendor_label, sys_label, True)
    service = sh(t, 'service list')
    names = ['android.hardware.' + s + '/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']] + ['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    missing = [n for n in names if n not in service]
    check(not missing, 'HAL missing ' + repr(missing))
    d.verify()
    log('PASS', boot_label, vendor_label, sys_label, 'A, 17 services, USB & TLS, kernel', item_b[3], 'modules', len(ids), 'bootTag', d.key)
    return d

def enter_twrp_sys(boot_label, vendor_label, sys_label):
    d = verify_android_sys(boot_label, vendor_label, sys_label)
    g = d.gate()
    check(g['displayCount'] == 1 and g['playing'] == 0, 'busy')
    if g['interactive']:
        check(sh(d.u, "dumpsys window displays |grep -cE 'mCurrentFocus=.*(com.android.launcher3/|NotificationShade|Keyguard)' || :") == '1', 'foreground')
    check(sh(d.u, 'settings get global adb_wifi_enabled') == '1', 'TLS off')
    power(d.u); d.verify()
    prev = d.key
    log('enter recovery for', sys_label)
    adb('-t', d.u, 'reboot', 'recovery', timeout=15)
    start = time.monotonic()
    while time.monotonic() - start < 90:
        if any(st == 'recovery' for _, st, _ in rows()):
            t = tw_find(); tw_state_sys(t, boot_label, vendor_label, sys_label); log('READY TWRP'); return prev, t
        if fastboot():
            s = fbgate()
            rc, out = run([FB, '-s', s, 'reboot', 'recovery'], 15)
            log('bootloader hop -> fastboot reboot recovery', rc, out.replace(s, '[unit]'))
            check(rc == 0, 'fb reboot recovery failed')
            start2 = time.monotonic()
            while time.monotonic() - start2 < 90:
                if any(st == 'recovery' for _, st, _ in rows()):
                    t = tw_find(); tw_state_sys(t, boot_label, vendor_label, sys_label); log('READY TWRP'); return prev, t
                time.sleep(0.5)
            raise RuntimeError('no TWRP after fastboot reboot recovery')
        time.sleep(0.4)
    raise RuntimeError('no recovery or bootloader within 90s')

def main():
    if sys.argv[1] == 'verify':
        verify_android_sys(sys.argv[2], sys.argv[3], sys.argv[4])
        return
    op, boot_label, vendor_label, old_s, new_s = sys.argv[1:6]
    check(re.fullmatch('[a-z0-9-]{2,24}', op), 'op')
    check(boot_label in BOOTS and vendor_label in VENDORS and old_s in SYSTEMS and new_s in SYSTEMS and old_s != new_s, f'args {old_s} {new_s} known={list(SYSTEMS)}')
    local(BOOTS[boot_label][:3]); local(VENDORS[vendor_label][:3]); local(SYSTEMS[old_s]); local(SYSTEMS[new_s])
    marker = PROOF / (op + '.attempt')
    with exclusive():
        stage_owner()
        check(not marker.exists(), 'attempt exists')
        check(not fastboot() and not any(st in ('recovery', 'sideload') for _, st, _ in rows()), 'other transport')
        prev, t = enter_twrp_sys(boot_label, vendor_label, old_s)
        dst = prepare_system(t, SYSTEMS[new_s])
        tw_state_sys(t, boot_label, vendor_label, old_s); stage_owner(); local(SYSTEMS[new_s])
        check(tw_find() == t and sh(t, 'sha256sum ' + dst).split()[0] == SYSTEMS[new_s][2], 'staged mismatch')
        with marker.open('x') as f:
            f.write(utc() + ' ' + SYSTEMS[new_s][2])
        log('single system_a write', op, SYSTEMS[new_s][1], SYSTEMS[new_s][2])
        out = sh(t, 'set -e; dd if=' + dst + ' of=' + SPATH + ' bs=4194304 conv=fsync; blockdev --flushbufs ' + SPATH + '; echo SYNC_DONE', 180)
        check('SYNC_DONE' in out, 'sync incomplete')
        verify_parts_sys(t, boot_label, vendor_label, new_s, False); gpt(t, False)
        log('TWRP exact readback passed')
        check(tw_find() == t, 'transport changed')
        adb('-t', t, 'reboot', timeout=15)
        log('rebooted; monitoring 90s')
        reconnect(op, prev)
        verify_android_sys(boot_label, vendor_label, new_s)
        write(PROOF / (op + '.receipt.json'), dict(
            boot=boot_label, vendor=vendor_label, system=new_s, finished=utc(), readback=True,
            transport='USB + paired TLS', hash=SYSTEMS[new_s][2], rollback=SYSTEMS[old_s][2],
            surfaceflinger=expected_sf_sha(new_s),
        ))
        log('VERIFIED', op, boot_label, vendor_label, new_s)

if __name__ == '__main__':
    main()
