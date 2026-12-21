from pathlib import Path
import difflib,sys
s=Path(sys.argv[1]).read_text()
i=s.index('\tret = tb371fc_smb5_verify(port);',s.index('static int tb371fc_smb5_set_sink('))
j=s.index('\tif (!sink) {',i)
k=s.index('\t\tret = regmap_write(',j)
new=s[:i]+'\n\t/* Revoke pending APSD even if the first register read fails. */\n'+s[j:k]+'\t}\n\n'+s[i:j]+'\tif (!sink) {\n'+s[k:]
f='drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c'
Path('0011-detach.patch').write_bytes(''.join(difflib.unified_diff(s.splitlines(True),new.splitlines(True),'a/'+f,'b/'+f)).encode())
Path('fixed.c').write_text(new)
body=Path('edge.c').read_text()
def span(t):
 a=t.index('static int tb371fc_smb5_set_sink(')
 b=t.index('static int tb371fc_smb5_set_adapter_allowance(',a)
 return t[a:b]
assert body.count(span(s))==1
body=body.replace(span(s),span(new))
cases=r"""
 assert(!p.sink_enabled && !p.apsd_allowed && !p.apsd_tcpc && writes==before);
 int faults[]={TB371FC_SMB5_PERPH_TYPE,TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE,
 TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG,TB371FC_SMB5_USBIN_ICL_CFG,
 TB371FC_SMB5_AICL_ICL_STATUS,TB371FC_SMB5_CMD_ICL_OVERRIDE_REG,
 TB371FC_SMB5_USBIN_ICL_OPTIONS_REG,TB371FC_SMB5_USBIN_CMD_IL};
 for(unsigned j=0;j<sizeof(faults)/sizeof(*faults);j++){
  assert(!set(0,5000)&&!tb371fc_smb5_set_sink(&p,&tc,true));
  detect(TB371FC_SMB5_APSD_DCP_BIT);assert(ICL==1500);
  fault=faults[j];
  assert(tb371fc_smb5_set_sink(&p,&tc,false)==-EIO);
  fault=-1;before=writes;
  detect(TB371FC_SMB5_APSD_DCP_BIT);
  assert(!p.sink_enabled&&!p.apsd_allowed&&!p.apsd_tcpc&&!p.apsd_target_ma&&!p.apsd_dwork.work.queued&&before==writes);
  assert(!tb371fc_smb5_set_sink(&p,&tc,false)&&ICL==500);
 }
 puts("PASS 8 detach faults, no late writes, retry and reattach");
"""
Path('regression.c').write_text(body.replace(' puts("PASS explicit',cases+'\n puts("PASS explicit'))
