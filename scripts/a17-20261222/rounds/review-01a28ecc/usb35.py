"""python usb35.py <PROJECT_ROOT> -- source contract checks only."""
from pathlib import Path
import sys,re
base=Path(sys.argv[1])
d=base/'handoff-20261219/usb-rndis'
cpp=(d/'UsbGadget.cpp').read_text()
rc=(d/'init.tb371fc.gadget.rc').read_text()
old=(base/'round1/ug03/aosp17/device/lenovo/tb371fc/usb/gadget/UsbGadget.cpp').read_text()
def profiles(s):
 return [line.strip()[1:-2].split(', ') for line in s.split('constexpr Profile profiles[] = {')[1].split('};')[0].splitlines() if line.strip()]
def check(c,r):
 p=profiles(c)
 assert len(p)==8 and [x[:-1] for x in p[:6]]==profiles(old)
 assert [x[-1] for x in p[:6]]==['false','false','true','true','true','true']
 assert p[6:]==[['F::RNDIS','"0x4ee3"','"rndis"','"rndis.gs4"','false'],['int64_t(F::RNDIS) | F::ADB','"0x4ee4"','"rndis_adb"','"rndis.gs4"','false']]
 for token in ['if (!ffs) return true;', 'fn("adb", true)', 'for (int i : {2, 1})','if (!disconnect()) return false;', 'current = selectProfile(p) ? &p : nullptr;', 'if (!current) return;', 'IN_CLOSE_WRITE','uevent_open_socket']:
  assert token in c,token
 for token in ['idVendor 0x18d1','mkdir /config/usb_gadget/g1/functions/rndis.gs4','interface.rndis/compatible_id "RNDIS"','interface.rndis/sub_compatible_id "5162001"','os_desc/use 1','os_desc/qw_sign "MSFT100"']:
  assert token in r,token
check(cpp,rc)
for token in ['0x4ee3','0x4ee4','if (!ffs) return true;', 'fn("adb", true)','{2, 1}', 'uevent_open_socket','5162001','interface.rndis/compatible_id','os_desc/use 1']:
 try:check(cpp.replace(token,'BAD'),rc.replace(token,'BAD'))
 except AssertionError:continue
 raise AssertionError(token)
print("PASS source checks: 8 profiles, 9 invalid mutations rejected. No service executed.")
