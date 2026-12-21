"""Extract the exact rollback readback and remove paths. No hardware access."""
from pathlib import Path
v=Path(__file__).resolve().parent/'host10C'
s=(v/'pps/tb371fc_smb1396_pps.c').read_text()
c=(v/'stop.c').read_text()
c=c[:c.index('int main(void)')]
i=s.index('static int smb_hw_init_locked(')
j=s.index('\t/* Window',i)
c+=s[i:j].replace('smb_hw_init_locked','gate_before_configuration')+' return 42;\n}\n'
c+=r'''
static struct power_supply contract={2};
static int cancelled,locked,unregistered,errors,refs;
struct i2c_client {struct tb371fc_smb1396 *drvdata;};
#define i2c_get_clientdata(x) (x)->drvdata
#define find_tcpm_psy() (refs++,&contract)
#define power_supply_put(x) (--refs)
#define mutex_lock(x) do{assert(cancelled&&!locked);locked++;}while(0)
#define mutex_unlock(x) do{assert(locked==1);locked--;}while(0)
#define cancel_delayed_work_sync(x) do{assert(!locked);cancelled++;}while(0)
#define wakeup_source_unregister(x) do{unregistered++;}while(0)
#define msleep(x) assert(x==20)
#define dev_err(...) (++errors)
'''
c=c.replace('hw_state,ws,','hw_state,ws,').replace('int state,hw_state,ws,','void *ws;int state,hw_state,')
c+=s[s.index('static void tb371fc_smb1396_remove('):s.index('static void tb371fc_smb1396_shutdown(')]
c+=r'''
int main(void) {
 struct tb371fc_smb1396 p={0};
 struct i2c_client cl={&p};
 for(fault=1; fault<=5; fault++) {
   p.switcher_en=true;assert(gate_before_configuration(&p)<0&&p.switcher_en);
 }
 fault=0;assert(gate_before_configuration(&p)==42&&!p.switcher_en);
 puts("PASS switch write/control/mode faults block configuration, readback required");
 p.hw_state=SMB_HW_INIT_FAILED;p.state=CP_IDLE;
 int start=writes;tb371fc_smb1396_remove(&cl);
 assert(writes==start&&!locked&&!refs&&!errors);
 p.state=CP_STOPPING;p.stop_reason="init_failed";p.ws=&p;p.ws_held=1;held=1;
 cancelled=0;tb371fc_smb1396_remove(&cl);
 assert(!held&&!errors&&!refs&&unregistered==1&&writes==start+1&&requests==0);
 puts("PASS FAILED idle remove no writes, STOPPING remove confirms off without changing TCPM");
 p.state=CP_STOPPING;p.ws=&p;p.ws_held=1;held=1;fault=1;cancelled=0;
 tb371fc_smb1396_remove(&cl);
 assert(!refs&&!locked&&errors==1&&unregistered==2&&writes==start+4&&p.state==CP_STOPPING);
 puts("LIMIT permanent bus loss: 3 writes, error reported, source unregistered, shutdown unconfirmed");
}
'''
(v/'remove.c').write_bytes(c.encode())
