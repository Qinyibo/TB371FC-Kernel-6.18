"""Reboot only, following the already recorded successful boot_a write."""
from deploy10 import *
def main():
 chk(sys.argv[1:]==['--boot-after-confirmed-10A'],'mode')
 logtext=(V/'10A-write.log').read_text(encoding='utf-16')
 chk(logtext.count('Writing')==1 and re.search(r"Writing 'boot_a'\s+OKAY",logtext) and 'flash return 0' in logtext,'one write required')
 tag=json.loads((V/'.local-10A.json').read_text())
 s=wait_fb(tag);f=variables(s)
 chk(f['current-slot']=='a' and f['slot-unbootable:a']=='no' and f['product']=='spinel' and f['is-userspace']=='no' and int(f['slot-retry-count:a'])>=4,'state')
 with (V/'.10A-returned').open('x') as guard:guard.write(str(time.time()))
 rc,_=call([FB,'-s',s,'reboot'],timeout=12)
 chk(rc==0,'reboot')
 log('Normal reboot only',datetime.datetime.now().isoformat())
 u,w=reconnect(tag)
 health(u,w,post=True)
 hals(u);live.sample(w)
 log('PASS readback and new boot')
if __name__=='__main__':main()
