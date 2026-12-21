"""Bounded, read-only observation via existing wireless pairing. Does not control data or charging."""
import sys,hashlib,json,subprocess
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'build-01a291a2-r2'
sys.path.insert(0,str(P))
from live10 import adb,identity,check
ctx=json.loads((P/'.field.json').read_text());w=ctx['t'];sig=identity(w)
check(len(sig)==5 and hashlib.sha256(('|'.join(sig[:3]+sig[-1:])).encode()).hexdigest()==ctx['token'],'wireless endpoint changed')
cmd=r'''su 0 sh -c "p=/sys/class/typec/port0; cd /sys/kernel/debug/regmap/0-02; test \"\$(cat range)\" = 0-ffff || exit 3; echo WATCH; last=unknown; for i in \$(seq 1 150); do now=\$(cat \$p/orientation /sys/class/udc/*/state /sys/class/power_supply/tcpm*/online); if [ \"\$now\" != \"\$last\" ]; then cat /proc/uptime; echo \$now; for a in 0x1307 0x1308 0x150b; do dd if=registers bs=9 skip=\$((a)) count=1 2>/dev/null; done; grep -E \"^DCTL |^DSTS \" /sys/kernel/debug/usb/a600000.usb/regdump; last=\$now; fi; sleep 0.45; done"'''
raise SystemExit(subprocess.call([adb,'-t',w,'shell',cmd]))
