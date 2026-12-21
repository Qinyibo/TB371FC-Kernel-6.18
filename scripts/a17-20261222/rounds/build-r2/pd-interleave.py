"""Combine the actual standby case and the actual completion path for each order."""
from pathlib import Path
p=Path('next.c')
s=p.read_text()
s=s[:s.index('int main(void){')]
s=s.replace('static int fault=-1;', 'static int fault=-1;')
s+=r'''
int main(void) {
 struct pmic_typec_port p={0};struct pmic_typec pm={&p};
 struct tcpc_dev tc={&pm,false,qcom_pmic_typec_port_set_current_limit};
 struct tcpm_port t={.tcpc=&tc,.supply_voltage=5000,.current_limit=500,.req_current_limit=3000,.req_supply_voltage=9000};
 regs[TB371FC_SMB5_PERPH_TYPE]=TB371FC_SMB5_CHGR_TYPE;
 assert(!tb371fc_smb5_set_sink(&p,&tc,true));
 unsigned direct=0,guarded=0,ambiguous=0;
 for(int d=0;d<2;d++){
  for (int mv=9000;mv<=12000;mv+=3000){
   for (unsigned ma=50;ma<=3000;ma+=50){
    for(int renewed=0;renewed<=1;renewed++){
     assert(!tb371fc_smb5_set_sink(&p,&tc,false));
     assert(!tb371fc_smb5_set_sink(&p,&tc,true));
     assert(!tcpm_set_current_limit(&t,500,5000));
     allow=BIT(3);
     t.req_supply_voltage=mv; t.req_current_limit=ma;
     apply(&t,d);assert(t.state==SNK_READY&&t.explicit_contract);
     assert(ICL<=ma&&ICL*mv<=24000000&&over&&!aicl);
     if(renewed)allow=BIT(3);
     t.req_supply_voltage=5000; t.req_current_limit=250;
     t.state=SNK_TRANSITION_SINK;
     standby(&t);
     int reduced=(ma*mv/1000>PD_P_SNK_STDBY_MW);
     if(reduced){
       assert(t.state==99&&ICL*mv<=PD_P_SNK_STDBY_MW*1000);
     }
     apply(&t,d);assert(t.state==SNK_READY&&t.explicit_contract&&t.supply_voltage==5000&&t.current_limit==250);
     assert(ICL==250&&!over);
     if(!renewed){assert(!allow&&aicl==mask);direct++;}
     else if(reduced){assert(!allow&&aicl==mask);guarded++;}
     else{assert(allow==BIT(3)&&!aicl);ambiguous++;}
     assert(!tb371fc_smb5_set_sink(&p,&tc,false));
     assert(!allow&&aicl==mask&&!over&&!p.apsd_allowed);
    }
   }
  }
 }
 printf("direct=%u renewed_with_standby=%u renewed_without_standby=%u\n",direct,guarded,ambiguous);
 assert(direct==240&&guarded==222&&ambiguous==18);
 puts("LIMIT 18 synthetic low-current renegotiations leave 08 and AICL off. Disconnect resets these bits.");
 return 0;
}
'''
Path('interleave.c').write_text(s)
