from fbguard import *
LEVEL='5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0'
L={'hash':LEVEL,'blocks':7729,'tcpm':'8dbd0eaba1d32924e36cbd8a0e41db27b7f54977','qcom_pmic_tcpm':NEWID}
OLD=R/'handoff-20261219/fs48/vendor-fs48.img'
UG=V/'images/vendor-ug35.img'
UGSHA='ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5'
def files():
 for p,n,h in [(OLD,110534656,VENDOR),(UG,110538752,UGSHA)]:
  chk(p.stat().st_size==n and sha(p.read_bytes())==h,'input integrity')
def enter():
 files();u,w=live.dual();sig=health(u,w,True,True,L)
 tag=json.loads((V/'.local-10A.json').read_text())
 chk(trusted(sig[1],tag) and not devices(),'trusted unit')
 salt=secrets.token_bytes(32)
 tag={'salt':salt.hex(),'unit':sha(salt+sig[1].encode()),'session':sha(salt+sig[2].encode()),'epoch':time.time()}
 with (V/'.local-ug35.json').open('x') as f:json.dump(tag,f)
 chk(call([live.adb,'-t',u,'reboot','recovery'],14)[0]==0,'reboot recovery')
 log('TWRP requested',datetime.datetime.now().isoformat())
for_dev=re.compile(r'^(\S+)\s+recovery\s+.*transport_id:(\d+)',re.M)
def wait_tw():
 tag=json.loads((V/'.local-ug35.json').read_text())
 start=time.monotonic()
 while time.monotonic()-start<80:
  dev=for_dev.findall(live.run('devices','-l'))
  if dev:
   chk(len(dev)==1 and trusted(dev[0][0],tag),'unexpected TWRP')
   return dev[0][1],tag
  time.sleep(.6)
 raise RuntimeError('recovery absent')
if __name__=='__main__':
 chk(sys.argv[1:]==['enter35'],'intent')
 enter()
 t,_=wait_tw()
 log('Recovery connected',t)
