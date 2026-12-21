"""Single-variable vendor_a TWRP flash & full verification for TB371FC /goal (V04 -> V05 -> V06 -> V07)."""
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import (
    TARGETS as BOOTS, ROOT, PROOF, VPATH, BPATH, SPATH, VKL, HWL, CFG, VK3, MEDIA,
    log, write, check, root, sh, js, local, trusted, gpt, power, kernel_id, Pair,
)
from install7 import exclusive, rows, fastboot, fbgate, run, tw_find, prepare_vendor, reconnect, adb, FB, utc
from vendor_flash import HW2, tw_state_custom

STAGE_DIRS = {
    'TU03-HWC02-DC': 'vendor-tu03-hwc02-dc',
    'TU03-HWC02-DC-AUD01': 'vendor-tu03-hwc02-dc-aud01',
    'TU03-HWC02-DC-AUD01-HDR10P': 'vendor-tu03-hwc02-dc-aud01-hdr10p',
    'TU03-HWC02-DC-AUD01-HDR10PB': 'vendor-tu03-hwc02-dc-aud01-hdr10pb',
    'TU03-HWC02-DC-AUD02-HDR10PB': 'vendor-tu03-hwc02-dc-aud02-hdr10pb',
    'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01': 'vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01',
    'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144': 'vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144',
    'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L': 'vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l',
    'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10': 'vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10',
    'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01-HZ144L-EGL10-HEVCENC': 'vendor-tu03-hwc02-dc-aud02-hdr10pb-jdsp01-hz144l-egl10-hevcenc',
}

def load_vendors():
    out = {}
    for label, sub in STAGE_DIRS.items():
        d = ROOT / sub
        sf = d / 'SHA256SUMS'
        if sf.exists():
            h, name = sf.read_text(encoding='utf8').strip().split()
            f = d / name
            if f.exists():
                out[label] = (f, f.stat().st_size, h, HW2)
    return out

VENDORS = load_vendors()

def stage_owner():
    current = os.environ['TB371FC_OWNER']
    active = [(a['id'], a['owner']) for a in js(ROOT.parent / 'queue.json') if a['state'] == 'active']
    check(any(tid in ('16', '17', '19', '11', '12', '13', '14', '23', '24') and own == current for tid, own in active),
          f'not owner of active task: active={active} expected={current}')

def verify_parts_stage(t, boot_label, vendor_label, android=True):
    for path, item in [(BPATH, BOOTS[boot_label][:3]), (VPATH, VENDORS[vendor_label][:3]), (SPATH, MEDIA)]:
        _, n, h = item
        out = (root if android else sh)(
            t, 'set -o pipefail; dd if=' + path + ' bs=4096 count=' + str(n // 4096) + ' 2>/dev/null | sha256sum', 85
        )
        check(out.split()[0] == h, 'wrong readback ' + path)
        log('verified', path, n, h)

def tw_state_stage(t, boot_label, vendor_label):
    check(tw_find() == t and trusted(adb('-t', t, 'get-serialno')) and adb('-t', t, 'get-state') == 'recovery', 'TWRP changed')
    def read(cmd): return sh(t, 'set -e; ' + cmd)
    ident = read('getprop ro.product.device;getprop ro.product.board;getprop ro.twrp.version;getprop ro.boot.slot_suffix;getprop ro.boot.verifiedbootstate').splitlines()
    check(ident == ['TB371FC', 'spinel', '3.7.1_12-0', '_a', 'orange'], 'TWRP model/slot')
    flags = read('cat /sys/class/typec/port0/data_role /sys/class/typec/port0/power_role /sys/class/typec/port0-partner/accessory_mode').split()
    check(flags == ['host', '[device]', 'source', '[sink]', 'none'], 'TWRP USB role')
    bat = read('cat /sys/class/power_supply/battery/temp /sys/class/power_supply/battery/capacity /sys/class/power_supply/battery/voltage_now /sys/class/power_supply/battery/status').split()
    check(100 <= int(bat[0]) <= 400 and 10 <= int(bat[1]) <= 100 and 3650000 <= int(bat[2]) <= 4490000 and bat[3] in ('Charging', 'Full'), 'TWRP power')
    log('TWRP', ident, flags, bat)
    geom = read('blockdev --getsize64 ' + BPATH + ';blockdev --getsize64 ' + VPATH + ';blockdev --getro ' + VPATH + ';blockdev --getsize64 ' + SPATH).split()
    check(geom == ['100663296', '580661248', '0', '1330266112'], 'geom')
    dm = read('readlink -f ' + VPATH).split('/')[-1]
    check(re.fullmatch('dm-[0-9]+', dm) and read('cat /sys/block/' + dm + '/dm/name') == 'vendor_a', 'dm')
    info = read('cat /proc/self/mountinfo').splitlines(); dn = read('cat /sys/block/' + dm + '/dev')
    check(all(s.split()[2] != dn and s.split()[4] not in ('/vendor', '/vendor_root') for s in info), 'vendor in use')
    check(any(s.split()[4] == '/tmp' and ' - tmpfs ' in s for s in info), 'tmpfs')
    check(not read('ls -A /sys/block/' + dm + '/holders'), 'dm busy')
    check(not re.search(r'^(fastbootd|dd|sideload|flash_image|updater|fsck.*|mkfs.*|tar)$', read('ps -A -o NAME'), re.M), 'other op')
    gpt(t, False)
    verify_parts_stage(t, boot_label, vendor_label, False)

def verify_android(boot_label, vendor_label, extra_hashes=None):
    stage_owner()
    item_b = BOOTS[boot_label]; item_v = VENDORS[vendor_label]
    d = Pair(); t = d.u
    check(trusted(d.tag[1]), 'wrong unit')
    d.verify()
    status = root(t, 'bootctl get-current-slot;bootctl get-active-boot-slot;bootctl is-slot-marked-successful 0;bootctl is-slot-bootable 0;getprop ro.boot.verifiedbootstate;getprop sys.boot_completed;getprop ro.build.id;uname -r;blockdev --getsize64 ' + BPATH + ';blockdev --getsize64 ' + VPATH + ';blockdev --getsize64 ' + SPATH).splitlines()
    check(status == ['0','0','1','1','orange','1','CP4A.261205.010','6.18.65-tb371fc-android16-firststage','100663296','580661248','1330266112'], 'slot/OS/size')
    gpt(t, True); power(t)
    check(root(t, 'zcat /proc/config.gz|sha256sum').split()[0] == CFG, 'config')
    check(kernel_id(t) == item_b[3], 'kernel ID')
    ids = js(ROOT / 'gc/live.json')['runningModules']
    for k, v in ids.items():
        check(''.join(root(t, 'od -An -tx1 -j16 /sys/module/' + k + '/notes/.note.gnu.build-id').split()) == v, 'mod ' + k)
    hashes = {
        VKL: VK3,
        HWL: item_v[3],
        '/system/bin/surfaceflinger': 'a5a6067f87734b40920c08bfd812ea871b9e82020cb9a0998d24f4a9523e4668',
        '/vendor/bin/hw/android.hardware.camera.provider-service.tb371fc': 'ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4',
        '/vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc': 'fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79',
    }
    if extra_hashes:
        hashes.update(extra_hashes)
    for line in root(t, 'sha256sum ' + ' '.join(hashes)).splitlines():
        h, name = line.split(); check(hashes.pop(name) == h, 'component ' + name + ' got ' + h)
    check(not hashes, 'missing files ' + repr(hashes))
    verify_parts_stage(t, boot_label, vendor_label, True)
    service = sh(t, 'service list')
    names = ['android.hardware.' + s + '/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']] + ['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    missing = [n for n in names if n not in service]; check(not missing, 'HAL missing ' + repr(missing))
    d.verify()
    log('PASS', boot_label, vendor_label, 'A, 17 services, USB & TLS, kernel', item_b[3], 'modules', len(ids), 'bootTag', d.key)
    return d

def enter_twrp(boot_label, vendor_label):
    d = verify_android(boot_label, vendor_label)
    g = d.gate(); check(g['displayCount'] == 1 and g['playing'] == 0, 'busy')
    if g['interactive']:
        check(sh(d.u, "dumpsys window displays |grep -cE 'mCurrentFocus=.*(com.android.launcher3/|NotificationShade|Keyguard)' || :") == '1', 'foreground')
    check(sh(d.u, 'settings get global adb_wifi_enabled') == '1', 'TLS off')
    power(d.u); d.verify()
    prev = d.key
    log('enter recovery for', vendor_label)
    adb('-t', d.u, 'reboot', 'recovery', timeout=15)
    start = time.monotonic()
    while time.monotonic() - start < 90:
        if any(st == 'recovery' for _, st, _ in rows()):
            t = tw_find(); tw_state_stage(t, boot_label, vendor_label); log('READY TWRP'); return prev, t
        if fastboot():
            s = fbgate()
            rc, out = run([FB, '-s', s, 'reboot', 'recovery'], 15)
            log('bootloader hop -> fastboot reboot recovery', rc, out.replace(s, '[unit]'))
            check(rc == 0, 'fb reboot recovery failed')
            start2 = time.monotonic()
            while time.monotonic() - start2 < 90:
                if any(st == 'recovery' for _, st, _ in rows()):
                    t = tw_find(); tw_state_stage(t, boot_label, vendor_label); log('READY TWRP'); return prev, t
                time.sleep(0.5)
            raise RuntimeError('no TWRP after fastboot reboot recovery')
        time.sleep(0.4)
    raise RuntimeError('no recovery or bootloader within 90s')

def parse_extra(args):
    extra = {}
    for a in args:
        k, v = a.split('=', 1)
        extra[k] = v
    return extra

def main():
    if sys.argv[1] == 'verify':
        verify_android(sys.argv[2], sys.argv[3], parse_extra(sys.argv[4:]))
        return
    op, boot_label, old_v, new_v = sys.argv[1:5]
    extra = parse_extra(sys.argv[5:])
    check(re.fullmatch('[a-z0-9-]{2,24}', op), 'op')
    check(boot_label in BOOTS and old_v in VENDORS and new_v in VENDORS and old_v != new_v, f'args {old_v} {new_v} known={list(VENDORS)}')
    local(BOOTS[boot_label][:3]); local(VENDORS[old_v][:3]); local(VENDORS[new_v][:3])
    marker = PROOF / (op + '.attempt')
    with exclusive():
        stage_owner()
        check(not marker.exists(), 'attempt exists')
        check(not fastboot() and not any(st in ('recovery', 'sideload') for _, st, _ in rows()), 'other transport')
        prev, t = enter_twrp(boot_label, old_v)
        dst = prepare_vendor(t, VENDORS[new_v][:3])
        tw_state_stage(t, boot_label, old_v); stage_owner(); local(VENDORS[new_v][:3])
        check(tw_find() == t and sh(t, 'sha256sum ' + dst).split()[0] == VENDORS[new_v][2], 'staged mismatch')
        with marker.open('x') as f: f.write(utc() + ' ' + VENDORS[new_v][2])
        log('single vendor_a write', op, VENDORS[new_v][1], VENDORS[new_v][2])
        out = sh(t, 'set -e; dd if=' + dst + ' of=' + VPATH + ' bs=1048576 conv=fsync; blockdev --flushbufs ' + VPATH + '; echo SYNC_DONE', 90)
        check('SYNC_DONE' in out, 'sync incomplete')
        verify_parts_stage(t, boot_label, new_v, False); gpt(t, False)
        log('TWRP exact readback passed')
        check(tw_find() == t, 'transport changed')
        adb('-t', t, 'reboot', timeout=15)
        log('rebooted; monitoring 90s')
        reconnect(op, prev)
        verify_android(boot_label, new_v, extra)
        write(PROOF / (op + '.receipt.json'), dict(
            boot=boot_label, vendor=new_v, finished=utc(), readback=True,
            transport='USB + paired TLS', hash=VENDORS[new_v][2], rollback=VENDORS[old_v][2],
            extra=extra,
        ))
        log('VERIFIED', op, boot_label, new_v)

if __name__ == '__main__':
    main()
