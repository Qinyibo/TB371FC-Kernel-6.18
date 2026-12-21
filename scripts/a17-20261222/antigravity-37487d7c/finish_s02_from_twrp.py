import sys
from pathlib import Path

SCRATCH = Path(r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
sys.path.insert(0, str(SCRATCH))
from system_flash_stage import (
    BOOTS, VENDORS, SYSTEMS, PROOF, SPATH,
    stage_owner, tw_state_sys, prepare_system, verify_parts_sys, verify_android_sys,
    expected_sf_sha,
)
from boot_flash import log, write, check, sh, local, gpt, utc, adb
from install7 import exclusive, tw_find, reconnect

def main():
    op = 's02'
    boot_label = 'AB30-DITHER-GC'
    vendor_label = 'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01'
    old_s = 'MEDIA32-HDR10P'
    new_s = 'MEDIA32-HDR10P2'
    marker = PROOF / (op + '.attempt')
    check(not marker.exists(), f'attempt exists: {marker}')
    log('attempt_exists:', marker.exists())
    local(BOOTS[boot_label][:3]); local(VENDORS[vendor_label][:3]); local(SYSTEMS[old_s]); local(SYSTEMS[new_s])
    with exclusive():
        stage_owner()
        t = tw_find()
        log('TWRP transport:', t)
        tw_state_sys(t, boot_label, vendor_label, old_s)
        dst = prepare_system(t, SYSTEMS[new_s])
        tw_state_sys(t, boot_label, vendor_label, old_s)
        stage_owner()
        local(SYSTEMS[new_s])
        check(tw_find() == t and sh(t, 'sha256sum ' + dst).split()[0] == SYSTEMS[new_s][2], 'staged mismatch')
        with marker.open('x') as f:
            f.write(utc() + ' ' + SYSTEMS[new_s][2])
        log('single system_a write', op, SYSTEMS[new_s][1], SYSTEMS[new_s][2])
        out = sh(t, 'set -e; dd if=' + dst + ' of=' + SPATH + ' bs=4194304 conv=fsync; blockdev --flushbufs ' + SPATH + '; echo SYNC_DONE', 180)
        check('SYNC_DONE' in out, 'sync incomplete')
        verify_parts_sys(t, boot_label, vendor_label, new_s, False)
        gpt(t, False)
        log('TWRP exact readback passed')
        check(tw_find() == t, 'transport changed')
        adb('-t', t, 'reboot', timeout=15)
        log('rebooted; monitoring 90s')
        reconnect(op, '33f18396e83c')
        verify_android_sys(boot_label, vendor_label, new_s)
        write(PROOF / (op + '.receipt.json'), dict(
            boot=boot_label, vendor=vendor_label, system=new_s, finished=utc(), readback=True,
            transport='USB + paired TLS', hash=SYSTEMS[new_s][2], rollback=SYSTEMS[old_s][2],
            surfaceflinger=expected_sf_sha(new_s),
        ))
        log('VERIFIED', op, boot_label, vendor_label, new_s)

if __name__ == '__main__':
    main()
