"""Single-variable vendor_a TWRP flash over active system_a=MEDIA32-HDR10P2 (V08 -> V09)."""
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boot_flash import (
    TARGETS as BOOTS, ROOT, PROOF, VPATH, BPATH, SPATH, VKL, HWL, CFG, VK3,
    log, write, check, root, sh, js, local, trusted, gpt, power, kernel_id, Pair,
)
from install7 import exclusive, rows, fastboot, fbgate, run, tw_find, prepare_vendor, reconnect, adb, FB, utc
from vendor_flash_stage import VENDORS, stage_owner
from system_flash_stage import SYSTEMS, expected_sf_sha, expected_gui_sha, verify_parts_sys

def tw_state_v(t, boot_label, vendor_label, sys_label):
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
    verify_parts_sys(t, boot_label, vendor_label, sys_label, False)

def verify_android_v(boot_label, vendor_label, sys_label, extra_hashes=None):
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
        '/system/bin/surfaceflinger': expected_sf_sha(sys_label),
        '/system/lib64/libgui.so': expected_gui_sha(sys_label),
        '/vendor/bin/hw/android.hardware.camera.provider-service.tb371fc': 'ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4',
        '/vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc': 'fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79',
    }
    if extra_hashes:
        hashes.update(extra_hashes)
    for line in root(t, 'sha256sum ' + ' '.join(hashes)).splitlines():
        h, name = line.split(); check(hashes.pop(name) == h, 'component ' + name + ' got ' + h)
    check(not hashes, 'missing files ' + repr(hashes))
    verify_parts_sys(t, boot_label, vendor_label, sys_label, True)
    service = sh(t, 'service list')
    names = ['android.hardware.' + s + '/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']] + ['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    missing = [n for n in names if n not in service]; check(not missing, 'HAL missing ' + repr(missing))
    d.verify()
    log('PASS', boot_label, vendor_label, sys_label, 'A, 17 services, USB & TLS, bootTag', d.key)
    return d

def main():
    op, boot_label, old_v, new_v, sys_label = sys.argv[1:6]
    extra = dict(a.split('=', 1) for a in sys.argv[6:])
    check(re.fullmatch('[a-z0-9-]{2,24}', op), 'op')
    check(boot_label in BOOTS and old_v in VENDORS and new_v in VENDORS and old_v != new_v and sys_label in SYSTEMS, 'args')
    local(BOOTS[boot_label][:3]); local(VENDORS[old_v][:3]); local(VENDORS[new_v][:3]); local(SYSTEMS[sys_label])
    marker = PROOF / (op + '.attempt')
    with exclusive():
        stage_owner()
        check(not marker.exists(), 'attempt exists')
        check(not fastboot() and not any(st in ('recovery', 'sideload') for _, st, _ in rows()), 'other transport')
        d = verify_android_v(boot_label, old_v, sys_label)
        g = d.gate(); check(g['displayCount'] == 1 and g['playing'] == 0, 'busy')
        if g['interactive']:
            check(sh(d.u, "dumpsys window displays |grep -cE 'mCurrentFocus=.*(com.android.launcher3/|NotificationShade|Keyguard)' || :") == '1', 'foreground')
        check(sh(d.u, 'settings get global adb_wifi_enabled') == '1', 'TLS off')
        power(d.u); d.verify()
        prev = d.key
        log('enter recovery for', new_v)
        adb('-t', d.u, 'reboot', 'recovery', timeout=15)
        start = time.monotonic()
        t = None
        while time.monotonic() - start < 90:
            if any(st == 'recovery' for _, st, _ in rows()):
                t = tw_find(); tw_state_v(t, boot_label, old_v, sys_label); log('READY TWRP'); break
            if fastboot():
                s = fbgate()
                rc, out = run([FB, '-s', s, 'reboot', 'recovery'], 15)
                log('bootloader hop -> fastboot reboot recovery', rc, out.replace(s, '[unit]'))
                check(rc == 0, 'fb reboot recovery failed')
                start2 = time.monotonic()
                while time.monotonic() - start2 < 90:
                    if any(st == 'recovery' for _, st, _ in rows()):
                        t = tw_find(); tw_state_v(t, boot_label, old_v, sys_label); log('READY TWRP'); break
                    time.sleep(0.5)
                break
            time.sleep(0.4)
        check(t is not None, 'no recovery within 90s')
        dst = prepare_vendor(t, VENDORS[new_v][:3])
        tw_state_v(t, boot_label, old_v, sys_label); stage_owner(); local(VENDORS[new_v][:3])
        check(tw_find() == t and sh(t, 'sha256sum ' + dst).split()[0] == VENDORS[new_v][2], 'staged mismatch')
        with marker.open('x') as f: f.write(utc() + ' ' + VENDORS[new_v][2])
        log('single vendor_a write', op, VENDORS[new_v][1], VENDORS[new_v][2])
        out = sh(t, 'set -e; dd if=' + dst + ' of=' + VPATH + ' bs=1048576 conv=fsync; blockdev --flushbufs ' + VPATH + '; echo SYNC_DONE', 90)
        check('SYNC_DONE' in out, 'sync incomplete')
        verify_parts_sys(t, boot_label, new_v, sys_label, False); gpt(t, False)
        log('TWRP exact readback passed')
        check(tw_find() == t, 'transport changed')
        adb('-t', t, 'reboot', timeout=15)
        log('rebooted; monitoring 90s')
        reconnect(op, prev)
        verify_android_v(boot_label, new_v, sys_label, extra)
        write(PROOF / (op + '.receipt.json'), dict(
            boot=boot_label, vendor=new_v, system=sys_label, finished=utc(), readback=True,
            transport='USB + paired TLS', hash=VENDORS[new_v][2], rollback=VENDORS[old_v][2],
            extra=extra,
        ))
        log('VERIFIED', op, boot_label, new_v, sys_label)

if __name__ == '__main__':
    main()
