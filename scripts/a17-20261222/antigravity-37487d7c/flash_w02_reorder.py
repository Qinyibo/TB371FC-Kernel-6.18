"""Single-variable boot_a flasher for W02-REORDER (modules.load reorder + ignore_loglevel).
Usage: python flash_w02_reorder.py reorder|rollback
"""
import hashlib, json, subprocess as sp, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import flash_v16_v17 as f

REORDER = (f.PROOF / 'hang-diag/boot-W02-REORDER-68b879f4.img', 31670272,
           '68b879f4ff66cff6c6257bbb23dc886cf24bbab93f857893761fdd93f600643b')
W02 = f.BOOT_W02
V18 = f.load_img('v18')
S04 = (f.PROOF / 's04-shade47/system-S04-SHADE47-79b9d64c.img', 1329352704,
       '79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd')

def verify_boot_state(target, label):
    u, w, key = f.pair_info()
    f.gpt(u, True); f.power(u)
    for path, item in [(f.BPATH, target), (f.VPATH, V18), (f.SPATH, S04)]:
        _, n, h = item
        out = f.root(u, f'set -o pipefail; dd if={path} bs=4096 count={n//4096} 2>/dev/null | sha256sum', 120)
        f.check(out.split()[0] == h, f'mismatch {path}: {out[:80]} != {h}')
        print(f'verified {path} {n} {h}', flush=True)
    svc = f.sh(u, 'service list')
    names = ['android.hardware.' + s + '/default' for s in ['usb.IUsb','usb.gadget.IUsbGadget','media.c2.IComponentStore','health.IHealth','audio.core.IModule','graphics.composer3.IComposer','sensors.ISensors','power.IPower','thermal.IThermal','wifi.IWifi','biometrics.fingerprint.IFingerprint','light.ILights']] + ['SurfaceFlinger:','battery:','usb:','media.player:','android.hardware.camera.provider.ICameraProvider/internal/0']
    missing = [n for n in names if n not in svc]
    f.check(not missing, f'missing services {missing}')
    wow = f.root(u, 'iw phy phy0 wowlan show')
    print('WoWLAN:', wow.replace('\n', ' | '), flush=True)
    print('TIMINGS:', f.root(u, 'dmesg | grep -E "qcom-pcie.*Device not found|Loaded kernel module.*(pci-pwrctrl|ath11k_pci|ktz8866|panel-novatek|hci_uart)|mhi mhi0:|switching to colour frame" | head -n 20'), flush=True)
    print(f'PASS {label} bootTag={key}', flush=True)
    return u, key

def main():
    mode = sys.argv[1]
    old_b, new_b, label = (W02, REORDER, 'W02-REORDER') if mode == 'reorder' else (REORDER, W02, 'W02-ROLLBACK')
    with f.exclusive():
        f.own()
        f.local(old_b); f.local(new_b); f.local(V18); f.local(S04)
        u, prev = verify_boot_state(old_b, 'PRE')
        print(f'rebooting to bootloader for {label}...', flush=True)
        f.adb('-t', str(u), 'reboot', 'bootloader', timeout=15)
        t0 = time.monotonic(); serial = None
        while time.monotonic() - t0 < 45:
            ds = f.fastboot()
            if ds:
                f.check(len(ds) == 1 and f.trusted(ds[0]), f'wrong fb {ds}')
                serial = ds[0]; break
            time.sleep(0.5)
        f.check(serial is not None, 'no fastboot in 45s')
        for k in ('product', 'is-userspace', 'unlocked', 'current-slot', 'slot-successful:a', 'slot-retry-count:a'):
            rc, out = f.run([f.FB, '-s', serial, 'getvar', k], 10)
            print('fb', k, out.replace('\n', ' '), flush=True)
        rc, out = f.run([f.FB, '-s', serial, 'flash', 'boot_a', str(new_b[0])], 60)
        print(f'flash rc={rc}\n{out}', flush=True)
        f.check(rc == 0, 'fastboot flash failed')
        rc, out = f.run([f.FB, '-s', serial, 'reboot'], 15)
        print(f'reboot rc={rc} {out}', flush=True)
        f.check(rc == 0, 'fastboot reboot failed')
        f.reconnect(prev)
        verify_boot_state(new_b, label)
        (f.PROOF / f'hang-diag/{mode}.receipt.json').write_text(json.dumps(dict(
            label=label, boot_sha=new_b[2], rollback_sha=old_b[2], vendor_sha=V18[2], system_sha=S04[2],
            finished=f.utc(), readback=True
        ), indent=2), encoding='utf8')
        print(f'VERIFIED {label}!', flush=True)

if __name__ == '__main__':
    main()
