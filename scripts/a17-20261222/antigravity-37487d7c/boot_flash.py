"""Single-variable boot_a flash & full verification for TB371FC #23 stacked kernels."""
import sys, os, re, time, json
from pathlib import Path

W = Path(r'<HOST_HOME>\Documents\Codex\2026-12-21\tb371fc-android-17-qpr2-ack-6-2\work')
sys.path.insert(0, str(W))
from install7 import *

TARGETS = {
    'AB30': (ROOT / 'ab30-pack/boot-ab30-01.img', 31666176, '14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252', '27581bbe627bc8353d25f5cac9e112710425a3f8'),
    'AB30-DITHER': (ROOT / 'ab30-dither-pack/boot-ab30-dither-01.img', 31666176, 'c61dd73ffcc29d32205818baac9de9b9d6c7752a678e4b4863a668bd76efecfd', '5b77f90a8b5b17ec5cf747569b84de94762a2b70'),
    'AB30-DITHER-GC': (ROOT / 'ab30-dither-gc-pack/boot-ab30-dither-gc-01.img', 31666176, 'df6d1f83b789e00a1acb04c98e7ee8366a2be8e8093ef48ca239661ac6be9594', '80a692594609c249de315b7534a968bc15a1ee26'),
}

def verify_live(boot_label, vendor_label):
    owner()
    item_b = TARGETS[boot_label]
    item_v = V[vendor_label]
    d = Pair(); t = d.u
    check(trusted(d.tag[1]), 'wrong unit')
    d.verify()
    status = root(t, 'bootctl get-current-slot;bootctl get-active-boot-slot;bootctl is-slot-marked-successful 0;bootctl is-slot-bootable 0;getprop ro.boot.verifiedbootstate;getprop sys.boot_completed;getprop ro.build.id;uname -r;blockdev --getsize64 ' + BPATH + ';blockdev --getsize64 ' + VPATH + ';blockdev --getsize64 ' + SPATH).splitlines()
    check(status == ['0','0','1','1','orange','1','CP4A.261205.010','6.18.65-tb371fc-android16-firststage','100663296','580661248','1330266112'], 'slot/OS/size: ' + repr(status))
    gpt(t, True); power(t)
    check(root(t, 'zcat /proc/config.gz|sha256sum').split()[0] == CFG, 'kernel config')
    kid = kernel_id(t)
    check(kid == item_b[3], f'wrong kernel ID: {kid} != {item_b[3]}')
    ids = js(ROOT / 'gc/live.json')['runningModules']
    for key, value in ids.items():
        check(''.join(root(t, 'od -An -tx1 -j16 /sys/module/' + key + '/notes/.note.gnu.build-id').split()) == value, 'module ' + key)
    hashes = {
        VKL: VK3,
        HWL: HW1 if vendor_label == 'TU03-HWC01' else HW0,
        '/system/bin/surfaceflinger': 'a5a6067f87734b40920c08bfd812ea871b9e82020cb9a0998d24f4a9523e4668',
        '/vendor/bin/hw/android.hardware.camera.provider-service.tb371fc': 'ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4',
        '/vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc': 'fb16b068842e4fc73171432e025947ef0204389d39b91a97abe004415b780f79',
    }
    for line in root(t, 'sha256sum ' + ' '.join(hashes)).splitlines():
        h, name = line.split(); check(hashes.pop(name) == h, 'component ' + name)
    check(not hashes, 'missing files')
    for path, item in [(BPATH, item_b[:3]), (VPATH, item_v), (SPATH, MEDIA)]:
        _, n, h = item
        out = root(t, 'set -o pipefail; dd if=' + path + ' bs=4096 count=' + str(n // 4096) + ' 2>/dev/null | sha256sum', 85)
        check(out.split()[0] == h, 'wrong readback ' + path)
        log('verified', path, n, h)
    service = sh(t, 'service list')
    names = ['android.hardware.' + s + '/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']] + ['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    missing = [n for n in names if n not in service]; check(not missing, 'HAL missing ' + repr(missing))
    d.verify()
    log('PASS', boot_label, vendor_label, 'A, 17 services, USB & TLS, kernel', kid, 'modules', len(ids), 'bootTag', d.key)
    return d

def main():
    op, old_b, new_b, vendor = sys.argv[1:]
    check(re.fullmatch('[a-z0-9-]{2,24}', op), 'op')
    check(old_b in TARGETS and new_b in TARGETS and old_b != new_b and vendor in V, 'args')
    local(TARGETS[old_b][:3]); local(TARGETS[new_b][:3]); local(V[vendor])
    marker = PROOF / (op + '.attempt')
    with exclusive():
        owner()
        check(not marker.exists(), 'attempt exists')
        check(not fastboot() and not any(st in ('recovery', 'sideload') for _, st, _ in rows()), 'other transport')
        d = verify_live(old_b, vendor)
        g = d.gate(); check(g['displayCount'] == 1 and g['playing'] == 0, 'busy')
        if g['interactive']:
            check(sh(d.u, "dumpsys window displays |grep -cE 'mCurrentFocus=.*(com.android.launcher3/|NotificationShade|Keyguard)' || :") == '1', 'foreground changed')
        check(sh(d.u, 'settings get global adb_wifi_enabled') == '1', 'TLS disabled')
        power(d.u); d.verify()
        prev = d.key
        log('enter bootloader for', op, old_b, '->', new_b)
        adb('-t', d.u, 'reboot', 'bootloader', timeout=15)
        start = time.monotonic()
        s = None
        while time.monotonic() - start < 90:
            if fastboot():
                s = fbgate()
                log('READY FASTBOOT for', op)
                break
            time.sleep(0.4)
        check(s is not None, 'no fastboot within 90s')
        item = TARGETS[new_b]
        owner(); local(item[:3]); check(fastboot() == [s], 'last peer')
        with marker.open('x') as f:
            f.write(utc() + ' ' + item[2])
        log('single boot_a write', op, item[1], item[2])
        rc, out = run([FB, '-s', s, 'flash', 'boot_a', item[0]], 80)
        out = out.replace(s, '[unit]')
        log('result', rc, out)
        check(rc == 0 and out.count("Sending 'boot_a'") == 1 and out.count("Writing 'boot_a'") == 1 and not re.search('Erasing|Setting current.slot|Switching slot', out, re.I), 'uncertain fastboot result')
        check(re.search(r"Sending 'boot_a' \(" + str(item[1] // 1024) + r" KB\)\s+OKAY", out) and re.search(r"Writing 'boot_a'\s+OKAY", out) and 'Finished. Total time:' in out, 'transfer/write failed')
        warning = [x.strip() for x in out.splitlines() if re.search('fail|error', x, re.I)]
        known = ["Fetching super (offset=0, size=100000)             FAILED (fetch:super:0x00000000:0x00100000 request failed: remote: 'unknown command')", "Failed to fetch first 1048576 bytes of super partition"]
        check(not warning or (warning == known and out.index('Fetching super') < out.index("Sending 'boot_a'")), 'unknown warning')
        check(fastboot() == [s] and var(s, 'current-slot') == 'a' and var(s, 'slot-unbootable:a') == 'no', 'after write A')
        check(run([FB, '-s', s, 'reboot'], 15)[0] == 0, 'fastboot reboot failed')
        log('rebooted; monitoring 90s')
        reconnect(op, prev)
        verify_live(new_b, vendor)
        write(PROOF / (op + '.receipt.json'), dict(boot=new_b, vendor=vendor, finished=utc(), readback=True, transport='USB + paired TLS', hash=item[2], buildID=item[3], rollback=TARGETS[old_b][2]))
        log('VERIFIED', op, new_b, vendor)

if __name__ == '__main__':
    if sys.argv[1] == 'verify':
        verify_live(sys.argv[2], sys.argv[3])
    else:
        main()
