"""Apply only the two ACK-specific deltas from the verified project scripts."""
from pathlib import Path
import re
d=Path('build/src/drivers/video/backlight')
k=d/'Kconfig'
f=d/'tb371fc-ktz8866.c'
s,n=re.subn(r'config BACKLIGHT_TB371FC_KTZ8866\n(?:\t.*\n)+\n','',k.read_text())
assert n==1
block=Path(__file__).with_name('ack-fix-ktz.sh').read_text().split('block = """',1)[1].split('"""',1)[0].replace('\\t','\t')
assert block.startswith("config BACKLIGHT_TB371FC_KTZ8866\n") and block.count('\n')==7
old='ret = gpiod_set_value_cansleep(bl->enable->desc[index], 1);'
new='ret = gpiod_direction_output(bl->enable->desc[index], 1);'
c=f.read_text()
assert c.count(old)==1
k.write_text(s.rstrip()+'\n\n'+block)
f.write_text(c.replace(old,new))
