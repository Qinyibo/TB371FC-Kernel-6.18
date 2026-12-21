import sys
from pathlib import Path

sys.path.insert(0, r'<HOST_HOME>\.gemini\antigravity\brain\37487d7c-c346-4d02-af34-43bcbcd80cd7\scratch')
from boot_flash import TARGETS as BOOTS, PROOF, VPATH, log, write, check, local, gpt, adb
from install7 import exclusive, tw_find, prepare_vendor, reconnect, utc
from vendor_flash_stage import VENDORS, stage_owner, tw_state_stage, verify_parts_stage, verify_android, parse_extra
from boot_flash import sh

op = 'v08'
boot_label = 'AB30-DITHER-GC'
old_v = 'TU03-HWC02-DC-AUD02-HDR10PB'
new_v = 'TU03-HWC02-DC-AUD02-HDR10PB-JDSP01'
extra = parse_extra(sys.argv[1:])
marker = PROOF / (op + '.attempt')

local(BOOTS[boot_label][:3])
local(VENDORS[old_v][:3])
local(VENDORS[new_v][:3])

with exclusive():
    stage_owner()
    check(not marker.exists(), 'attempt exists')
    t = tw_find()
    tw_state_stage(t, boot_label, old_v)
    dst = prepare_vendor(t, VENDORS[new_v][:3])
    tw_state_stage(t, boot_label, old_v)
    stage_owner()
    local(VENDORS[new_v][:3])
    check(tw_find() == t and sh(t, 'sha256sum ' + dst).split()[0] == VENDORS[new_v][2], 'staged mismatch')
    with marker.open('x') as f:
        f.write(utc() + ' ' + VENDORS[new_v][2])
    log('single vendor_a write', op, VENDORS[new_v][1], VENDORS[new_v][2])
    out = sh(t, 'set -e; dd if=' + dst + ' of=' + VPATH + ' bs=1048576 conv=fsync; blockdev --flushbufs ' + VPATH + '; echo SYNC_DONE', 90)
    check('SYNC_DONE' in out, 'sync incomplete')
    verify_parts_stage(t, boot_label, new_v, False)
    gpt(t, False)
    log('TWRP exact readback passed')
    check(tw_find() == t, 'transport changed')
    adb('-t', t, 'reboot', timeout=15)
    log('rebooted; monitoring 90s')
    reconnect(op, '9b92a1ae30c1')
    verify_android(boot_label, new_v, extra)
    write(PROOF / (op + '.receipt.json'), dict(
        boot=boot_label, vendor=new_v, finished=utc(), readback=True,
        transport='USB + paired TLS', hash=VENDORS[new_v][2], rollback=VENDORS[old_v][2],
        extra=extra,
    ))
    log('VERIFIED', op, boot_label, new_v)
