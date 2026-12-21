"""python3 pd15-replay.py <round1> <review-dir> <post-0013 kernel tree> in a clean host scratch directory."""
from pathlib import Path
import sys,subprocess as sp,hashlib,shutil
r,e,k=[Path(x).resolve() for x in sys.argv[1:]]
def run(*args,cwd=None):sp.run(list(map(str,args)),check=True,cwd=cwd)
t=Path('usb-post15')
d=Path('drivers/usb/typec/tcpm')
f=d/'tcpm.c'
q=d/'qcom/qcom_pmic_typec_port.c'
shutil.copytree(k/d/'qcom',t/d/'qcom')
(t/f).write_bytes((r/'board'/f).read_bytes().replace(b'\r\n',b'\n'))
def hashfile(x):return hashlib.sha256(x.read_bytes()).hexdigest()
assert hashfile(t/q)=='c1229d4eecb9dd480daf7ce7a15bda64147f37cd3d19495e43f01d34b33ef829'
for name in ('0014-tcpm-contract.patch','0015-fixed-5v.patch'):
 patch=e/name
 for args in (['--check'],[],['--check','-R']):
  run('git','-c','core.autocrlf=false','apply','--whitespace=error',*args,patch,cwd=t)
 print(name,hashfile(patch))
print('postimage',hashfile(t/q),hashfile(t/f))
run(sys.executable,e/'pd-pair.py',r,t)
run(sys.executable,e/'test-rp.py',r,t/q)
run(sys.executable,e/'pd-transition-test.py',r/'board'/f,t/f,'joined.c')
s=Path('contract-after.c').read_text()
i=s.index('  printf("5V direct')
j=s.index('  threshold_fault=-EIO;',i)
s=s[:i]+r'''
  assert(!allow&&aicl==mask&&ICL==500&&!over);
  for(unsigned int mv=9000;mv<=12000;mv+=3000){
   t.req_supply_voltage=mv;t.req_current_limit=2500;apply(&t,d);
   assert(over&&!aicl&&allow==(mv==9000?2:4));
   t.req_supply_voltage=5000;t.req_current_limit=250;apply(&t,d);
   assert(!allow&&aicl==mask&&!over&&ICL==250);
   assert(t.explicit_contract&&t.state==SNK_READY);
   unsigned int low=ICL;
   tb371fc_smb5_apsd_work(&p.apsd_dwork.work);
   assert(!p.apsd_allowed&&ICL==low);
  }
  assert(!set(2500,9000));
  allow=BIT(3);
  assert(!set(250,5000)&&allow==BIT(3)&&!aicl);
  assert(!set(2200,9000));
  assert(!set(0,5000)&&allow==BIT(1)&&!aicl);
  assert(!set(500,5000)&&!allow&&aicl==mask);
  allow=BIT(3);
  assert(!set(500,5000)&&allow==BIT(3));
  assert(!set(500,3300)&&allow==BIT(3));
  assert(!set(2500,9000));
  regs[TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG]|=0xc0;
  inject_cap=1;
  assert(!set(500,5000)&&allow==BIT(3)&&aicl==mask);
  assert((regs[TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG]&0xc0)==0xc0);
  for(int i=0;i<3;i++){
   t.req_supply_voltage=12000;t.req_current_limit=2000;apply(&t,d);
   assert(t.explicit_contract&&t.state==SNK_READY);
   t.req_supply_voltage=5000;t.req_current_limit=500;
   if(i==0)fault=TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE;
   if(i==1)fault=TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG;
   if(i==2)fail_write=TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE;
   t.aug_supply_req_pending=true;
   apply(&t,d);
   assert(t.state==ERROR_RECOVERY&&!t.explicit_contract&&t.aug_supply_req_status==-EIO);
   assert(!p.apsd_allowed&&!p.vbus_lock&&allow==BIT(2));
   fault=-1;fail_write=-1;
   apply(&t,d);assert(t.state==SNK_READY&&!allow&&aicl==mask);
  }
  printf("PASS d=%d direct 9/12->5, low current, preserve continuous, concurrent caps, rollback faults and retry\n",d);
''' +s[j:]
s=s.replace('static int fault=-1;', 'static int fault=-1,fail_write=-1,inject_cap;')
s=s.replace('writes++;regs[r]=v;', 'if ((int)r==fail_write)return -EIO;\n  writes++;regs[r]=v;')
s=s.replace('  return regmap_write(m,r,(regs[r]&~mask)|(val&mask));','''  if(inject_cap&&r==0x1344){inject_cap=0;regs[r]=BIT(3);}
  return regmap_write(m,r,(regs[r]&~mask)|(val&mask));''')
assert 'if(inject_cap' in s and 'if ((int)r==fail_write)' in s
Path('contract15.c').write_text(s)
