from pathlib import Path
import hashlib,difflib
v=Path(__file__).resolve().parent
o=v.parent/'review-01a28ecc'
base=v.parent/'round1'
f='tb371fc_smb1396_pps.c'
raw=(base/'pps'/f).read_bytes()
assert hashlib.sha256(raw).hexdigest()=='85f54f97d77c403d7a36cdca36e066d815a7b98b6e89417968203b5257ca131b'
s=before=raw.decode().replace('\r\n','\n')
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
def cut(a,b):
    global s
    i=s.index(a)
    s=s[:i]+s[s.index(b,i):]
cut('static int smb_confirm_switcher_off(', 'static int smb_hw_init_locked(')
replace('static int smb_hw_init_locked(', 'static int smb_identify(')
replace('\t/* Ensure switcher is OFF before configuration */','''\treturn 0;
}

static int smb_hw_init_locked(struct tb371fc_smb1396 *chip)
{
\tint rc;

\t/* Ensure switcher is OFF before configuration */''')
cut('static int smb_hw_init(struct', 'static struct power_supply *find_tcpm_psy')
i=s.index('\trc = smb_confirm_fixed_pd(tcpm_psy, &online);')
j=s.index('\tchip->req_vbus_mv = 0;',i)
old=s[i:j]
replace(old,'''\t/* Failed initialization never acquired a PPS contract. */
\tif (chip->hw_state == SMB_HW_READY) {
'''+''.join(('\t'+x if x.strip() else x) for x in old.splitlines(True))+'''\t}
''')
replace('''\t\trc = smb_hw_init(chip);
\t\tif (rc) {
\t\t\tdev_err_ratelimited''','''\t\t/* Never write a rollback command to an unidentified device. */
\t\trc = smb_identify(chip);
\t\tif (rc) {
\t\t\tchip->hw_state = SMB_HW_INIT_FAILED;
\t\t\tdev_err_ratelimited(&chip->client->dev,
\t\t\t\t\t    "SMB1396 identification failed: %d\\n", rc);
\t\t\tgoto out_resched;
\t\t}
\t\trc = smb_hw_init_locked(chip);
\t\tif (rc) {
\t\t\tchip->hw_state = SMB_HW_INIT_FAILED;
\t\t\tsmb_stop_cp(chip, tcpm_psy, "init_failed", 0);
\t\t\tdev_err_ratelimited''')
replace('''\t}
\tif (chip->hw_state != SMB_HW_READY)
\t\tgoto out_resched;
''','''\t\tchip->hw_state = SMB_HW_READY;
\t}
\tif (chip->hw_state != SMB_HW_READY)
\t\tgoto out_resched;
''')
replace('struct power_supply_config psy_cfg = {};\n\tint rc;', 'struct power_supply_config psy_cfg = {};')
cut('\tmutex_lock(&enable_lock);\n\tif (enable) {','\tpsy_cfg.drv_data = chip;')
replace('\tpsy_cfg.drv_data = chip;', '''\t/* The worker owns initialization and retries unconfirmed stops. */
\tpsy_cfg.drv_data = chip;''')
replace('if (chip->hw_state != SMB_HW_UNINIT) {','if (chip->hw_state == SMB_HW_READY || chip->state == CP_STOPPING) {')
replace('static int smb_hw_init_locked(struct tb371fc_smb1396 *chip)\n{\n\tint rc;', '''static int smb_confirm_switcher_off(struct tb371fc_smb1396 *chip, u8 *mode);

static int smb_hw_init_locked(struct tb371fc_smb1396 *chip)
{
\tu8 mode;
\tint rc;''')
replace('rc = smb_set_switcher(chip, false);', 'rc = smb_confirm_switcher_off(chip, &mode);')
t=v/'host10C'/'pps'
t.mkdir(parents=True,exist_ok=True)
(t/f).write_bytes(s.encode())
(v/'0016-pps-init-rollback.patch').write_bytes(''.join(difflib.unified_diff(before.splitlines(True),s.splitlines(True),'a/pps/'+f,'b/pps/'+f)).encode())
# Adapt the existing extraction test to the new single worker entry.
s=(o/'pps.py').read_text()
cut("c+=span('static int smb_confirm_switcher_off(',","c+=span('static int smb_confirm_switcher_off(struct")
replace('static int smb_hw_init_locked(void *p)', 'static int id_rc;\nstatic int smb_identify(void *p){return id_rc;}\nstatic int smb_hw_init_locked(void *p)')
replace('fault=i;t.online=2;', 'p.hw_state=SMB_HW_READY;fault=i;t.online=2;')
i=s.index(' fault=1;gate(&p,&t);int mark')
j=s.index('"""',i)
s=s[:i]+r''' int old=writes,tries=inits,req=requests;
 id_rc=-ENODEV;gate(&p,&t);
 assert(p.hw_state==SMB_HW_INIT_FAILED&&writes==old&&tries==inits&&requests==req&&!held);
 id_rc=0;t.online=2;
 for(int i=1;i<=5;i++){
  p.hw_state=SMB_HW_UNINIT;p.switcher_en=true;enable=true;fault=i;
  gate(&p,&t);int mark=writes,after=inits;
  assert(p.state==CP_STOPPING&&held==1&&p.hw_state==SMB_HW_INIT_FAILED);
  enable=false;
  for(int j=0;j<100;j++)gate(&p,&t);
  assert(writes==mark+100&&held==1&&p.state==CP_STOPPING&&inits==after);
  fault=0;gate(&p,&t);
  assert(!p.switcher_en&&!held&&p.state==CP_IDLE&&p.hw_state==SMB_HW_INIT_FAILED);
  assert(requests==req&&t.online==2);
  enable=true;
  for(int j=0;j<100;j++)gate(&p,&t);
  assert(inits==after&&writes==mark+101);
 }
 puts("PASS unknown ID zero writes, 5 rollback faults x 100 pending polls, recovery, no foreign contract writes, no automatic reinit");
'''+s[j:]
(t.parent/'fault-test.py').write_bytes(s.encode())
