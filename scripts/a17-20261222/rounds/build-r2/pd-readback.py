"""Protect fixed-5V completion without writing a CONTINUOUS allowance or inventing a new mode."""
from pathlib import Path
import sys,hashlib,difflib
v=Path(__file__).resolve().parent
k=Path(sys.argv[1])
f='drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c'
s=(k/f).read_text()
assert hashlib.sha256(s.encode()).hexdigest()=='815c557357c9b828d3ea453db042e6eb414899f0d9909ac783a49d5bb4aa8853'
i=s.index('static int tb371fc_smb5_exit_fixed_hv(')
j=s.index('static int tb371fc_smb5_set_sink(',i)
helper=s[i:j]
helper=helper.replace('unsigned int mode;', 'unsigned int mode, aicl;')
a=helper.index('\tif (mode != TB371FC_SMB5_FORCE_9V')
helper=helper[:a]+'''	if (mode == TB371FC_SMB5_FORCE_9V || mode == TB371FC_SMB5_FORCE_12V) {
		ret = tb371fc_smb5_set_aicl(port, true);
		if (ret)
			return ret;

		/* A concurrent Source_Cap write must keep its CONTINUOUS bit. */
		ret = regmap_update_bits(port->regmap,
					 TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE,
					 TB371FC_SMB5_FORCE_9V | TB371FC_SMB5_FORCE_12V, 0);
		if (ret)
			return ret;
	} else if (mode != TB371FC_SMB5_ADAPTER_ALLOW_CONTINUOUS) {
		return 0;
	}

	/*
	 * Source_Cap may have replaced a fixed allowance before PS_RDY.
	 * Do not guess the intended voltage or overwrite a pending Request.
	 * A 5 V handoff with AICL still disabled must not be acknowledged.
	 */
	ret = regmap_read(port->regmap, TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG, &aicl);
	if (ret)
		return ret;

	return (aicl & TB371FC_SMB5_AICL_EN_BIT) ? 0 : -EIO;
}

'''
new=s[:i]+helper+s[j:]
new=new.replace('#define TB371FC_SMB5_FORCE_12V\t\t\t\tBIT(2)','#define TB371FC_SMB5_FORCE_12V\t\t\t\tBIT(2)\n#define TB371FC_SMB5_ADAPTER_ALLOW_CONTINUOUS\t\tBIT(3)')
new=new.replace('val = BIT(3); /* CONTINUOUS for PPS and intermediate PD voltages */','val = TB371FC_SMB5_ADAPTER_ALLOW_CONTINUOUS;')
assert '#define TB371FC_SMB5_ADAPTER_ALLOW_CONTINUOUS' in new
path=Path('readback.c')
path.write_text(new)
base=k/Path(f).parent
h=base/'qcom_pmic_typec.h'
p=base/'qcom_pmic_typec_pdphy.c'
defines=''.join(line for line in p.read_text().splitlines(True) if line.startswith('#define TB371FC_SMB5_'))
assert defines.count('#define')==2 and defines in p.read_text()
header=h.read_text().replace('struct pmic_typec {','/* PM8150B input allowance shared by PD reception and sink control. */\n'+defines+'\nstruct pmic_typec {')
phy=p.read_text().replace(defines+'\n','')
assert phy!=p.read_text()
port=''.join(line for line in new.splitlines(True) if not line.startswith(('#define TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE','#define TB371FC_SMB5_ADAPTER_ALLOW_CONTINUOUS')))
diff=''
for fpath,post in [(h,header),(p,phy),(k/f,port)]:
 name=fpath.relative_to(k).as_posix()
 diff+=''.join(difflib.unified_diff(fpath.read_text().splitlines(True),post.splitlines(True),'a/'+name,'b/'+name))
 print(fpath.name,hashlib.sha256(post.encode()).hexdigest())
(v/'10B-verify-aicl.patch').write_bytes(diff.encode())
for test in ['interleave','next']:
 body=Path(test+'.c').read_text()
 a=body.index('static int tb371fc_smb5_exit_fixed_hv(')
 b=body.index('static int tb371fc_smb5_set_sink(',a)
 body=body[:a]+helper+body[b:]
 body='#define TB371FC_SMB5_ADAPTER_ALLOW_CONTINUOUS BIT(3)\n'+body.replace('val = BIT(3); /* CONTINUOUS for PPS and intermediate PD voltages */','val = TB371FC_SMB5_ADAPTER_ALLOW_CONTINUOUS;')
 if test=='interleave':
  before='''     apply(&t,d);assert(t.state==SNK_READY&&t.explicit_contract&&t.supply_voltage==5000&&t.current_limit==250);
     assert(ICL==250&&!over);
     if(!renewed){assert(!allow&&aicl==mask);direct++;}
     else if(reduced){assert(!allow&&aicl==mask);guarded++;}
     else{assert(allow==BIT(3)&&!aicl);ambiguous++;}'''
  rep='''     int done=t.aug_supply_req_complete;
     t.aug_supply_req_pending=true;
     apply(&t,d);
     assert(ICL==250&&!over);
     if(renewed&&!reduced) {
      assert(allow==BIT(3)&&!aicl);ambiguous++;
      assert(t.state==ERROR_RECOVERY&&!t.explicit_contract&&t.supply_voltage!=5000);
      assert(t.aug_supply_req_status==-EIO&&t.aug_supply_req_complete==done+1);
     } else {
      assert(t.state==SNK_READY&&t.explicit_contract&&t.supply_voltage==5000&&t.current_limit==250);
      assert(!allow&&aicl==mask);
      if(renewed)guarded++;else direct++;
      tcpm_aug_supply_req_complete(&t,0);
     }'''
  assert before in body
  body=body.replace(before,rep).replace('LIMIT 18 synthetic low-current renegotiations leave 08 and AICL off. Disconnect resets these bits.', 'PASS 18 ambiguous transitions rejected, no false contract or direct rewrite of 08, native stop recovers')
  body=body.replace(' puts("PASS 18',r'''
 assert(!tb371fc_smb5_set_sink(&p,&tc,true));allow=BIT(3);
 regs[TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG]=0xd4;
 assert(!set(500,5000)&&allow==BIT(3)&&aicl==mask);
 fault=TB371FC_SMB5_USBIN_AICL_OPTIONS_CFG;
 assert(set(500,5000)==-EIO&&allow==BIT(3));
 fault=-1;
 assert(!set(500,5000)&&allow==BIT(3));
 puts("PASS 18''')
 Path(test+'-guard.c').write_text(body)
print('guarded port',hashlib.sha256(new.encode()).hexdigest())
