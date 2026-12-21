"""Faithful dequeue vs requeue interleaving from ACK workqueue.c and the real PMIC callbacks."""
from pathlib import Path
import sys,subprocess as sp,hashlib,difflib
v=Path(__file__).resolve().parent
o=v.parent/'review-01a28ecc'
r=v.parent/'round1'
file='drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c'
orig=v.parent/'review-01a291a2/host10A/usb-tcpm-check'/file
old=orig.read_text()
assert hashlib.sha256(old.encode()).hexdigest()=='c1229d4eecb9dd480daf7ce7a15bda64147f37cd3d19495e43f01d34b33ef829'
key='\tif (!port->sink_enabled || !port->apsd_allowed)\n\t\tgoto out;'
assert old.count(key)==1
new=old.replace(key,'''	/* A newer request may have rearmed the timer while we waited for vbus_lock. */
	if (!port->sink_enabled || !port->apsd_allowed ||
	    delayed_work_pending(&port->apsd_dwork))
		goto out;''')
(v/'10A-after-0012.patch').write_bytes(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),'a/'+file,'b/'+file)).encode())
for phase,src in [('before',old),('after',new)]:
 d=v/'apsd'/phase
 d.mkdir(exist_ok=True,parents=True)
 target=d/'qcom_pmic_typec_port.c'
 target.write_bytes(src.encode())
 sp.run([sys.executable,'-B',o/'test-rp.py',r,target],check=True,cwd=d)
 c=(d/'check-rp.c').read_text()
 c='#define delayed_work_pending(x) ((x)->work.queued)\n'+c.replace('#define detect(value) do {regs[','#define detect(value) do {p.apsd_dwork.work.queued=0;regs[')
 assert 'queued=0;regs[' in c
 extra=r'''
 for(int reconnect=0;reconnect<=1;reconnect++) {
  MISC=ATTACHED;SNK=SNK_RP_STD;
  regs[TB371FC_SMB5_APSD_STATUS]=TB371FC_SMB5_APSD_DONE_BIT;
  regs[TB371FC_SMB5_APSD_RESULT]=TB371FC_SMB5_APSD_DCP_BIT;
  assert(!set(0,5000));assert(!tb371fc_smb5_set_sink(&p,&tc,true));
  assert(p.apsd_dwork.work.queued);
  /* Previous invocation already dequeued, now sleeping on vbus_lock. */
  p.apsd_dwork.work.queued=0;
  if(reconnect){
   assert(!tb371fc_smb5_set_sink(&p,&tc,false));
   assert(!tb371fc_smb5_set_sink(&p,&tc,true));
  }else assert(!set(100,5000));
  assert(!set(0,5000));assert(ICL==500&&p.apsd_dwork.work.queued);
  unsigned int n=writes;
  tb371fc_smb5_apsd_work(&p.apsd_dwork.work);
  printf("reconnect=%d stale callback writes=%u ICL=%u mA\n",reconnect,writes-n,ICL);
#ifdef FIXED
  assert(n==writes&&ICL==500);
#else
  assert(n+1==writes&&ICL==1500);
#endif
  assert(p.apsd_dwork.work.queued);
  detect(TB371FC_SMB5_APSD_SDP_BIT);
  assert(ICL==500&&!p.apsd_dwork.work.queued);
  assert(!set(0,5000));detect(TB371FC_SMB5_APSD_DCP_BIT);assert(ICL==1500);
  assert(!set(100,5000));detect(TB371FC_SMB5_APSD_DCP_BIT);assert(ICL==100);
  assert(!tb371fc_smb5_set_sink(&p,&tc,false));
 }
 puts("PASS normal, stale reentry, detach/reattach, new sample, explicit ceiling");
'''
 idx=c.rindex(' return 0;')
 (d/'race.c').write_bytes((c[:idx]+extra+c[idx:]).encode())
 print(phase,hashlib.sha256(src.encode()).hexdigest())
