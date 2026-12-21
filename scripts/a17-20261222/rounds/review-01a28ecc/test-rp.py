"""python3 test-rp.py /path/to/round1 /path/to/patched/qcom_pmic_typec_port.c
Generate check-rp.c in an empty host directory. No modification of the kernel tree."""
import sys,re
from pathlib import Path
root=Path(sys.argv[1])
src=Path(sys.argv[2]).read_text()
script=(root/'power-test.py').read_text()
ns={'source':src}
exec(script[script.index('def span('):script.index('with tempfile.TemporaryDirectory()')],ns)
body=ns['body']
defs=('TYPEC_MISC_STATUS_REG','TYPEC_SNK_STATUS_REG','CC_ATTACHED','SNK_SRC_MODE',
 'TYPEC_VBUS_DETECT','TYPEC_VBUS_ERROR_STATUS','TYPEC_WATER_DETECTION_STATUS',
 'DETECTED_SNK_TYPE_MASK','SNK_RP_STD','CC_ORIENTATION','SNK_RP_1P5','SNK_RP_3P0')
defines='\n'.join(re.search(r'^#define\s+'+name+r'\s+.*$',src,re.M)[0] for name in defs)
body=body.replace('u32 apsd_target_ma,apsd_retry;', 'bool debouncing_cc; u32 base,apsd_retry;')
body=body.replace('static int tb371fc_smb5_verify(',defines+'\n#define READ_ONCE(x) (x)\nstatic int tb371fc_smb5_verify(')
body=body.replace(' struct pmic_typec_port p={0};',r'''
 struct pmic_typec_port p={0};
 p.base=0x1500;
 #define MISC (regs[p.base+TYPEC_MISC_STATUS_REG])
 #define SNK (regs[p.base+TYPEC_SNK_STATUS_REG])
 #define ATTACHED (CC_ATTACHED|TYPEC_VBUS_DETECT)
 MISC=ATTACHED;
 SNK=SNK_RP_STD;
''')
tests=r'''
 /* Independent, single sink, two plug orientations. Never carry DCP over. */
 for(unsigned int dir=0;dir<2;dir++){
  MISC=ATTACHED|(dir?CC_ORIENTATION:0);
  for(unsigned int raw=0;raw<128;raw++){
   SNK=raw;
   assert(!set(0,5000)&&ICL==500);
   detect(TB371FC_SMB5_APSD_DCP_BIT);
   assert(ICL==(raw==SNK_RP_STD?1500:500));
  }
 }
 SNK=SNK_RP_STD;
 for(unsigned int raw=0;raw<256;raw++){
  MISC=raw;
  assert(!set(0,5000)&&ICL==500);
  detect(TB371FC_SMB5_APSD_CDP_BIT);
  assert(ICL==(((raw & 0xf1)==0x21)?1500:500));
 }
 MISC=ATTACHED;
 p.debouncing_cc=true;
 assert(!set(0,5000));detect(TB371FC_SMB5_APSD_DCP_BIT);assert(ICL==500);
 p.debouncing_cc=false;
 for(unsigned int i=0;i<2;i++){
  assert(!set(0,5000));unsigned int before=writes;
  fault=p.base+(i?TYPEC_MISC_STATUS_REG:TYPEC_SNK_STATUS_REG);
  assert(tb371fc_smb5_default_rp(&p)==-EIO);
  detect(TB371FC_SMB5_APSD_DCP_BIT);assert(writes==before && ICL==500);
  fault=-1;
 }
 assert(!set(0,5000));detect(TB371FC_SMB5_APSD_DCP_BIT);assert(ICL==1500);
 SNK=SNK_RP_3P0;
 assert(!set(0,5000)&&ICL==500);detect(TB371FC_SMB5_APSD_DCP_BIT);assert(ICL==500);
 assert(!set(3000,5000)&&ICL==3000);
 SNK=SNK_RP_1P5;assert(!set(1500,5000)&&ICL==1500);
 SNK=SNK_RP_STD;
 for(unsigned int ma=50;ma<=500;ma+=50){
  assert(!set(0,5000));assert(!set(ma,5000));
  unsigned int before=writes;
  for(int i=0;i<128;i++)detect(i);
  assert(before==writes && ICL==ma && !p.apsd_allowed);
 }
 assert(!set(0,9000)&&!p.apsd_allowed&&ICL==0);
 assert(!set(0,5000));fault=TB371FC_SMB5_PERPH_TYPE;
 assert(set(0,5000)==-EIO);
 fault=-1;w=writes;detect(TB371FC_SMB5_APSD_DCP_BIT);
 assert(writes==w&&!p.apsd_allowed);
 puts("PASS 2 x 128 CC types, 256 status bytes, debounce, read errors, stale DCP, explicit limits, 1280 late callbacks");
 int faults[]={TB371FC_SMB5_PERPH_TYPE,TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE,
 TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG,TB371FC_SMB5_USBIN_ICL_CFG,
 TB371FC_SMB5_AICL_ICL_STATUS,TB371FC_SMB5_CMD_ICL_OVERRIDE_REG,
 TB371FC_SMB5_USBIN_ICL_OPTIONS_REG,TB371FC_SMB5_USBIN_CMD_IL};
 for(unsigned j=0;j<sizeof(faults)/sizeof(*faults);j++){
  assert(!set(0,5000)&&!tb371fc_smb5_set_sink(&p,&tc,true));
  detect(TB371FC_SMB5_APSD_DCP_BIT);assert(ICL==1500);
  fault=faults[j];assert(tb371fc_smb5_set_sink(&p,&tc,false)==-EIO);
  fault=-1;w=writes;detect(TB371FC_SMB5_APSD_DCP_BIT);
  assert(!p.sink_enabled&&!p.apsd_allowed&&!p.apsd_tcpc&&!p.apsd_dwork.work.queued&&w==writes);
  assert(!tb371fc_smb5_set_sink(&p,&tc,false)&&ICL==500);
 }
 assert(!p.vbus_lock);
 puts("PASS 8 detach failures with late DCP, recovery, no lock leak");
 return 0;
'''
body=body[:body.index(' puts("PASS')]+''' puts("PASS original power-test including 128 x 436 x 100");\n'''+tests+'\n}\n'
Path('check-rp.c').write_text(body)
