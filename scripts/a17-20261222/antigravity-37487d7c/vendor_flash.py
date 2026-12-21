"""Single-variable vendor_a TWRP flash & full verification for TB371FC #23 V03/V04."""
import sys, os, re, time, json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import TARGETS as BOOTS, ROOT, PROOF, W, VPATH, BPATH, SPATH, VKL, HWL, CFG, VK3, HW1, MEDIA
from boot_flash import log, write, check, root, sh, js, owner, local, trusted, gpt, power, kernel_id, Pair
from install7 import exclusive, rows, fastboot, fbgate, run, tw_find, prepare_vendor, reconnect, adb, FB, utc, sha

HW2 = '35d591917c7fe70bbd51f190096d7863318a2b520d4384bcc6e27ee016f9ce85'
XML_SHA = None  # computed from live scratch file

VENDORS = {
    'TU03-HWC01': (ROOT / 'vendor-tu03-hwc/vendor-TU03-HWC01-2098e83b.img', 110546944, '2098e83b3f9aa11205d9c61ad6d85e66da57b6335bd12c6f6873487298ee2519', HW1),
    'TU03-HWC02': (ROOT / 'vendor-tu03-hwc02/vendor-TU03-HWC02-3e74589f.img', 110546944, '3e74589ffaabe4441d0c4b1151d480bb58e5eac4e506e7ca12245c65654f7a29', HW2),
}

def load_v04():
    d = ROOT / 'vendor-tu03-hwc02-dc'
    if (d / 'SHA256SUMS').exists():
        h, name = (d / 'SHA256SUMS').read_text().strip().split()
        f = d / name
        VENDORS['TU03-HWC02-DC'] = (f, f.stat().st_size, h, HW2)

def verify_parts_custom(t, boot_label, vendor_label, android=True):
    for path, item in [(BPATH, BOOTS[boot_label][:3]), (VPATH, VENDORS[vendor_label][:3]), (SPATH, MEDIA)]:
        _, n, h = item
        out = (root if android else sh)(t, 'set -o pipefail; dd if=' + path + ' bs=4096 count=' + str(n // 4096) + ' 2>/dev/null | sha256sum', 85)
        check(out.split()[0] == h, 'wrong readback ' + path)
        log('verified', path, n, h)

def tw_state_custom(t, boot_label, vendor_label):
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
    verify_parts_custom(t, boot_label, vendor_label, False)

def verify_android(boot_label, vendor_label):
    owner()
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
    for line in root(t, 'sha256sum ' + ' '.join(hashes)).splitlines():
        h, name = line.split(); check(hashes.pop(name) == h, 'component ' + name)
    check(not hashes, 'missing files')
    verify_parts_custom(t, boot_label, vendor_label, True)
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
            t = tw_find(); tw_state_custom(t, boot_label, vendor_label); log('READY TWRP'); return prev, t
        if fastboot():
            # TB371FC reboot recovery often lands in bootloader first (seen in V01 & V02).
            s = fbgate()
            rc, out = run([FB, '-s', s, 'reboot', 'recovery'], 15)
            log('bootloader hop -> fastboot reboot recovery', rc, out.replace(s, '[unit]'))
            check(rc == 0, 'fb reboot recovery failed')
            start2 = time.monotonic()
            while time.monotonic() - start2 < 90:
                if any(st == 'recovery' for _, st, _ in rows()):
                    t = tw_find(); tw_state_custom(t, boot_label, vendor_label); log('READY TWRP'); return prev, t
                time.sleep(0.5)
            raise RuntimeError('no TWRP after fastboot reboot recovery')
        time.sleep(0.4)
    raise RuntimeError('no recovery or bootloader within 90s')

def main():
    load_v04()
    if sys.argv[1] == 'verify':
        verify_android(sys.argv[2], sys.argv[3]); return
    op, boot_label, old_v, new_v = sys.argv[1:]
    check(re.fullmatch('[a-z0-9-]{2,24}', op), 'op')
    check(boot_label in BOOTS and old_v in VENDORS and new_v in VENDORS and old_v != new_v, 'args')
    local(BOOTS[boot_label][:3]); local(VENDORS[old_v][:3]); local(VENDORS[new_v][:3])
    marker = PROOF / (op + '.attempt')
    with exclusive():
        owner()
        check(not marker.exists(), 'attempt exists')
        check(not fastboot() and not any(st in ('recovery', 'sideload') for _, st, _ in rows()), 'other transport')
        prev, t = enter_twrp(boot_label, old_v)
        dst = prepare_vendor(t, VENDORS[new_v][:3])
        tw_state_custom(t, boot_label, old_v); owner(); local(VENDORS[new_v][:3])
        check(tw_find() == t and sh(t, 'sha256sum ' + dst).split()[0] == VENDORS[new_v][2], 'staged mismatch')
        with marker.open('x') as f: f.write(utc() + ' ' + VENDORS[new_v][2])
        log('single vendor_a write', op, VENDORS[new_v][1], VENDORS[new_v][2])
        out = sh(t, 'set -e; dd if=' + dst + ' of=' + VPATH + ' bs=1048576 conv=fsync; blockdev --flushbufs ' + VPATH + '; echo SYNC_DONE', 90)
        check('SYNC_DONE' in out, 'sync incomplete')
        verify_parts_custom(t, boot_label, new_v, False); gpt(t, False)
        log('TWRP exact readback passed')
        check(tw_find() == t, 'transport changed')
        adb('-t', t, 'reboot', timeout=15)
        log('rebooted; monitoring 90s')
        reconnect(op, prev)
        verify_android(boot_label, new_v)
        write(PROOF / (op + '.receipt.json'), dict(boot=boot_label, vendor=new_v, finished=utc(), readback=True, transport='USB + paired TLS', hash=VENDORS[new_v][2], rollback=VENDORS[old_v][2]))
        log('VERIFIED', op, boot_label, new_v)

if __name__ == '__main__':
    main()
