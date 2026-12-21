"""Replay the project's name-limited, read-only snapshots. No device access."""
from pathlib import Path
from statistics import median
import csv,re,json,hashlib
here=Path(__file__).resolve().parent
def check(ok,n):
 if not ok: raise ValueError(n)
def read(n):
 d=(here/n).read_bytes()
 return d.decode('utf-16' if d[:2]==b'\xff\xfe' else 'utf-8-sig').replace('\r','')
def row(f,sw,label,orientation,source,code):
 text=read(f+'.log')
 regs=dict(re.findall(r'^([0-9a-f]{4}): ([0-9a-f]{2})$',text,re.M))
 def value(k):return re.search('^'+k+'=(.+)$',text,re.M)[1]
 check(value('power_role')=='[sink]' and value('data_role')=='host [device]' and value('enable')=='N' and 'USB powered: true' in text, f+' role')
 check(value('orientation')==orientation and regs['1308']==code,f+' classification')
 if source=='PD':
  check(value('power_operation_mode')=='usb_power_delivery' and value('voltage_now')=='12000000' and value('current_max')=='2000000',f+' contract')
 else:check(value('power_operation_mode')=='default' and value('voltage_now')=='5000000',f+' legacy')
 ma=int(regs['1370'],16)*50
 check(regs['1370']==regs['1106']==regs['1108'],f+' ICL/AICL')
 check(ma=={'PD':2000,'SDP':500,'DCP':1500,'FLOAT':500}[source],f+' policy')
 check(int(regs['1307'],16)&1,f+' done')
 nums=[int(x) for x in text.splitlines() if x.isdecimal()]
 check(len(nums)==6,f+' ADC')
 vi=[(nums[i]/1e6, nums[i+1]*5/1e6) for i in range(0,6,2)]
 v=median(x[0] for x in vi);a=median(x[1] for x in vi);w=median(x*y for x,y in vi)
 check(ma*.0008<a<ma*.00105,f+' input')
 pack=int(value('current_now'))/1000
 if source=='DCP':
  check(value('status')=='Charging' and pack<0,f+' net')
  if sw=='BC12':check(value('state')=='not attached',f+' device mode')
 if source=='SDP':check(value('state')=='configured',f+' PC data')
 return [sw,label,'正' if orientation=='normal' else '反',source,regs['1307']+'/'+code,str(ma),f'{v:.3f}',f'{a:.3f}',f'{w:.2f}',f'{-pack:+.0f}',value('state'),f+'.log']
items=[
 ('usb-a2','NET35','vivo 原线','normal','FLOAT','10'),
 ('usb-a4','NET35','vivo 原线','reverse','FLOAT','10'),
 ('usb-a-debugoff2','NET35','vivo 原线关调试','reverse','FLOAT','10'),
 ('source-control-2','NET35','vivo 电脑线','normal','FLOAT','10'),
 ('control-after-restore','受控实验','vivo 电脑线','normal','DCP','08'),
 ('control-dcp-hold','受控实验','vivo 电脑线 5 分钟','normal','DCP','08'),
 ('bc12-direct-before','NET35','电脑热插','normal','FLOAT','10'),
 ('bc12-coldpc','BC12','电脑开机','normal','SDP','01'),
 ('bc12-vivo-pcwire-2','BC12','vivo 电脑线','normal','DCP','08'),
 ('bc12-vivo-original-rev2','BC12','vivo 原线','reverse','DCP','08'),
 ('bc12-vivo-original-normal2','BC12','vivo 原线','normal','DCP','08'),
 ('bc12-s3-next','BC12','双 C','reverse','PD','02'),
 ('bc12-hotpc','BC12','电脑热插','normal','SDP','01'),
 ('bc12-pc-rev','BC12','电脑热插','reverse','SDP','01')]
results=[row(*x) for x in items]
raw=read('compare-wall1.log')
check([x for x in re.findall(r'RUN=(\d) HALT=(\d)',raw)]==[('1','0')]+[('0','1')]*5+[('1','0')],'isolated run')
seq=read('bc12-s4.log')
check(re.search(r'unknown not attached 0.*?1308: 00.*?DCTL = 0x0.*?reverse not attached 1.*?DCTL = 0x0.*?reverse configured 1.*?1308: 01.*?DCTL = 0x8',seq,re.S),'detach to enumerate')
check('same boot True' in read('bc12-hotpc.log'),'same boot')
w=read('attach-write.log')
mf=json.loads(read('attach/manifest.json'))
check(w.count("Writing 'boot_a'")==1 and w.count('PASS same boot')==2,'pre/post')
check('read by-name/boot_a '+str(mf['size'])+' '+mf['sha'] in w and all(v in w for v in mf['modules'].values()),'running code')
check(w.count('read mapper/vendor_a 110538752 ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5')==2,'UG35')
check(w.count('read mapper/system_a 1330266112 c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf')==2,'MEDIA32')
for name,pid in [('tether','4ee4'),('mtp','4ee2'),('ptp','4ee6'),('final-check','4ee7')]:
 v=read('bc12-'+name+'.log')
 check('0x'+pid in v and 'configured' in v,name)
check(read('bc12-https.log').count('HTTPS verified 200')>=2,'network')
for r,n in [('8ccaa88fa952',1048833),('13c3afc88ff3',5972)]:
 files=list((here/('TB35-'+r)).iterdir())
 check(len(files)==2 and files[0].stat().st_size==n and files[0].read_bytes()==files[1].read_bytes(),r+' WPD')
 check(hashlib.sha256(files[0].read_bytes()).hexdigest() in read('bc12-TB35-'+r+'-check.log'),'Android digest')
 check('PASS removed' in read('bc12-TB35-'+r+'-remove.log'),'cleanup')
check('samples_removed' in read('bc12-final-check.log'),'final')
with (here/'attach/measurements.csv').open('w',newline='',encoding='utf-8-sig') as f:
 wr=csv.writer(f);wr.writerow(['版本','测试组合','平板插头','电源','状态/结果','目标和实际限流 mA','板端电压 V','输入电流估计 A','输入功率估计 W','电池净充电 mA 正充负放','USB 数据状态','本地证据'])
 for r in results:wr.writerow(r);print(*r[:4], r[8],r[9])
print('PASS',len(results),'snapshots, real UDC and power state changes, readback, data modes and sample cleanup')
