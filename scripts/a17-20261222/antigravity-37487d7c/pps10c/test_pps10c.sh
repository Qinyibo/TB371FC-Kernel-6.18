#!/bin/sh
set -eu
set -o pipefail
SCRATCH=<HOST_HOME>/.gemini/antigravity/brain/37487d7c-c346-4d02-af34-43bcbcd80cd7/scratch/pps10c
ORIG=/mnt/e/TB371FC-Repair-1219/round1/pps/tb371fc_smb1396_pps.c
P16=/mnt/e/TB371FC-Repair-1219/review-01a291a2/0016-pps-init-rollback.patch
P17="$SCRATCH/0017-pps-remove-dead-i2c-fallback.patch"
HOST10C=/mnt/e/TB371FC-Repair-1219/review-01a291a2/host10C
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-w08/pps10c
mkdir -p "$OUT"

WORK=$(mktemp -d /var/tmp/pps10c.XXXXXX)
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/pps"
# Verify exact 0016 baseline (LF normalized) from host10C/pps/ (ORIG is CRLF; 10C.md specifies bfc602ad...)
cp "$HOST10C/pps/tb371fc_smb1396_pps.c" "$WORK/pps/tb371fc_smb1396_pps.c"
echo "85f54f97d77c403d7a36cdca36e066d815a7b98b6e89417968203b5257ca131b  $ORIG" | sha256sum -c -
h16=$(sha256sum "$WORK/pps/tb371fc_smb1396_pps.c" | cut -c1-64)
test "$h16" = "bfc602ad702cf13eb7ee57dbe33081fba9267b2e9fe8f08426f7f6ceb9d8b3d3"
echo "P16_SHA_OK $h16"

(cd "$WORK" && patch -p1 < "$P17")
h17=$(sha256sum "$WORK/pps/tb371fc_smb1396_pps.c" | cut -c1-64)
echo "P17_SHA_OK $h17"
cp "$WORK/pps/tb371fc_smb1396_pps.c" "$OUT/tb371fc_smb1396_pps.c"
cp "$P17" "$OUT/0017-pps-remove-dead-i2c-fallback.patch"

# Run host10C fault-test + stop.c + updated remove.c (verifying lock order & dead-I2C Fixed PD fallback)
mkdir -p "$WORK/host"
cd "$WORK/host"
python3 "$HOST10C/fault-test.py" "$WORK"
gcc -std=gnu11 -Wall -Wextra -Wno-unused-parameter -Wno-unused-variable -o stop stop.c && ./stop | tee "$OUT/stop.log"

python3 - "$WORK/pps/tb371fc_smb1396_pps.c" "$HOST10C/remove.c" "$WORK/host/remove_p17.c" <<'PY'
import sys, re
src = open(sys.argv[1]).read()
old_rm = open(sys.argv[2]).read()
# Extract updated tb371fc_smb1396_remove
i = src.index('static void tb371fc_smb1396_remove(')
j = src.index('\nstatic void tb371fc_smb1396_shutdown(')
new_rm_fn = src[i:j]
# Patch remove.c harness: add enable_lock / dev_crit / lock-order check + new test assertions
k1 = old_rm.index('static void tb371fc_smb1396_remove(')
k2 = old_rm.index('\n\nint main(void)')
head = old_rm[:k1]
head = head.replace(
    'struct tb371fc_smb1396 {void *ws;int state,',
    'struct tb371fc_smb1396 {void *ws;int lock,poll_work;int state,'
)
head = head.replace(
    '#define mutex_lock(x) do{assert(cancelled&&!locked);locked++;}while(0)\n#define mutex_unlock(x) do{assert(locked==1);locked--;}while(0)',
    'static int enable_lock, crit_errors;\n'
    '#define mutex_lock(x) do{assert(cancelled);if((void*)(x)==&enable_lock){assert(!locked);locked|=1;}else{assert(locked==1);locked|=2;}}while(0)\n'
    '#define mutex_unlock(x) do{if((void*)(x)==&enable_lock){assert(locked==1);locked&=~1;}else{assert(locked==3);locked&=~2;}}while(0)\n'
    '#define dev_crit(...) (++crit_errors)'
)
tail = """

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
 assert(writes==start&&!locked&&!refs&&!errors&&!crit_errors);
 p.state=CP_STOPPING;p.stop_reason="init_failed";p.ws=&p;p.ws_held=1;held=1;
 cancelled=0;tb371fc_smb1396_remove(&cl);
 assert(!held&&!errors&&!crit_errors&&!refs&&unregistered==1&&writes==start+1&&requests==0);
 puts("PASS FAILED idle remove no writes, STOPPING remove confirms off without changing TCPM");
 /* Case 3: INIT_FAILED+STOPPING permanent bus loss -> latch enable=false, dev_crit, NO TCPM write */
 enable=true;contract.online=2;p.state=CP_STOPPING;p.hw_state=SMB_HW_INIT_FAILED;p.ws=&p;p.ws_held=1;held=1;fault=1;cancelled=0;
 tb371fc_smb1396_remove(&cl);
 assert(!enable&&!refs&&!locked&&crit_errors==1&&unregistered==2&&writes==start+4&&contract.online==2&&requests==0);
 puts("PASS INIT_FAILED+STOPPING permanent bus loss: enable latched off, dev_crit, TCPM untouched");
 /* Case 4: READY permanent bus loss while TCPM is on PPS -> latch enable=false, dev_crit, TCPM forced to Fixed PD (online=1)! */
 enable=true;contract.online=2;p.state=CP_ACTIVE;p.hw_state=SMB_HW_READY;p.ws=&p;p.ws_held=1;held=1;fault=1;cancelled=0;
 tb371fc_smb1396_remove(&cl);
 assert(!enable&&!refs&&!locked&&crit_errors==2&&unregistered==3&&writes==start+7&&contract.online==1&&requests==1);
 puts("PASS READY permanent bus loss: enable_lock->chip->lock, enable latched off, dev_crit, TCPM dropped to Fixed PD");
 return 0;
}
"""
open(sys.argv[3], 'w').write(head + new_rm_fn + tail)
PY
gcc -std=gnu11 -Wall -Wextra -Wno-unused-parameter -Wno-unused-variable -o remove_p17 remove_p17.c && ./remove_p17 | tee "$OUT/remove.log"
echo "PPS10C_HOST_TESTS_PASS"
