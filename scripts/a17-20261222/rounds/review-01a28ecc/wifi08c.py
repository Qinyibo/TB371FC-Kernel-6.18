"""Extract diff snippets only. python wifi08c.py /path/to/wifi-recovery.patch; gcc radio.c -o radio && ./radio"""
from pathlib import Path
import sys,re
s=Path(sys.argv[1]).read_text()
h=re.split(r'^@@[^\n]*\n',s,flags=re.M)[1:]
assert len(h)==4
c='''#include <assert.h>
#include <stdio.h>
static int reg,thermal,mac,debug,dp,destroy;
#define test_bit(a,b) reg
#define ath11k_thermal_unregister(a) thermal++
#define ath11k_mac_unregister(a) mac++
#define ath11k_debugfs_pdev_destroy(a) debug++
#define ath11k_mac_destroy(a) destroy++
#define ath11k_dp_pdev_free(a) dp++
'''
for i,block in enumerate(h):
 lines=[l[1:] for l in block.splitlines() if l.startswith((' ','+'))]
 keep=[l for l in lines if 'if (!test_bit(' in l or re.search(r'ath11k_(thermal_unregister|mac_unregister|debugfs_pdev_destroy|mac_destroy|dp_pdev_free)\(',l)]
 c+='static void part%d(void){\n'%i+'\n'.join(keep)+'\n}\n'
c+='''
int main(void){
 reg=1;
 for(int j=0;j<100;j++){part0();part1();part2();part3();}
 assert(!thermal&&!mac&&!debug&&!destroy&&dp==200);
 reg=0;part0();assert(thermal==1&&mac==1&&debug==1&&dp==201);
 part1();assert(destroy==1);part2();assert(destroy==2);
 puts("PASS 4 separate fragments x 100 registered, plus unregistered unwind checks. No full call graph.");
 return 0;
}'''
Path('radio.c').write_text(c)
