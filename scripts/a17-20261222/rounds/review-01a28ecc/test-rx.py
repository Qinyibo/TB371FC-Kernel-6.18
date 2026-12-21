"""Generate host test for the actual RX function. Args: round1, post-0013 tree."""
from pathlib import Path
import sys,re,tarfile
r=Path(sys.argv[1])
with tarfile.open(r/'ack-61865.tar.gz','r|gz') as t:
 m=next(i for i in t if i.name=='kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/include/linux/usb/pd.h')
 pd=t.extractfile(m).read().decode()
assert 'PD_DATA_SOURCE_CAP = 1,' in pd
c=r'''
#include <stdio.h>
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <errno.h>
#ifndef EPROTO
#define EPROTO 71
#endif
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint16_t __le16;
#define BIT(n) (1u<<(n))
#define le16_to_cpu(x) (x)
#define PD_DATA_SOURCE_CAP 1
#define dev_dbg(...) ((void)0)
#define dev_vdbg(...) ((void)0)
#define dev_warn(...) ((void)0)
#define dev_err_ratelimited(...) ((void)0)
#define of_machine_is_compatible(x) board
#define spin_lock_irqsave(lock,flags) do{(flags)=1;assert(!locked++);}while(0)
#define spin_unlock_irqrestore(lock,flags) do{assert((flags)==1 && --locked==0);}while(0)
'''
for name in ('PD_HEADER_EXT_HDR','PD_HEADER_CNT_SHIFT','PD_HEADER_CNT_MASK','PD_HEADER_TYPE_SHIFT','PD_HEADER_TYPE_MASK','PD_MAX_PAYLOAD'):
 c+=re.search(r'^#define\s+'+name+r'\s+.*$',pd,re.M)[0]+'\n'
for name in ('cnt','cnt_le','type','type_le'):
 c+=re.search(r'static inline unsigned int pd_header_'+name+r'\(.*?\n}',pd,re.S)[0]+'\n'
c+=r'''
#pragma pack(push,1)
struct pd_message {uint16_t header; uint32_t payload[PD_MAX_PAYLOAD];};
#pragma pack(pop)
struct device {int dummy;};
struct pmic_typec_pdphy {struct device *dev;int base,lock,regmap,tcpm_port;};
static unsigned int raw,header,fault,acks,allowed,passed,locked,board=1;
static int regmap_read(int m,int a,unsigned int *v){
 if(a==USB_PDPHY_RX_SIZE_REG){*v=raw;return fault==1?-EIO:0;}
 assert(a==USB_PDPHY_RX_STATUS_REG);*v=0;return fault==2?-EIO:0;
}
static int regmap_bulk_read(int m,int a,u8 *p,unsigned int n){
 assert(a==USB_PDPHY_RX_BUFFER_REG&&n>=2&&n<=30);memset(p,0,n);memcpy(p,&header,2);return fault==3?-EIO:0;
}
static int regmap_write(int m,int a,int v){
 if(a==USB_PDPHY_RX_ACKNOWLEDGE_REG){assert(!v);acks++;return fault==5?-EIO:0;}
 assert(a==TB371FC_SMB5_USBIN_ADAPTER_ALLOW_OVERRIDE&&v==TB371FC_SMB5_ADAPTER_ALLOW_CONTINUOUS);
 allowed++;return fault==4?-EIO:0;
}
#define tcpm_pd_receive(...) do{assert(!locked);passed++;}while(0)
'''
src=(r/'charge/qcom_pmic_typec_pdphy.c').read_text()
defs='\n'.join(l for l in src.splitlines() if l.startswith(('#define USB_PDPHY_RX_', '#define TB371FC_SMB5_')))
c=c.replace('#pragma pack(push,1)',defs+'\n#pragma pack(push,1)')
for fn,path in [('before',r/'charge/qcom_pmic_typec_pdphy.c'),('after',Path(sys.argv[2])/'drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_pdphy.c')]:
 s=path.read_text()
 c+=s[s.index('static void qcom_pmic_typec_pdphy_pd_receive('):s.index('static irqreturn_t qcom_pmic_typec_pdphy_isr(')].replace('qcom_pmic_typec_pdphy_pd_receive',fn)
c+=r'''
static struct pmic_typec_pdphy phy;
static void test(unsigned int bytes, unsigned int h, unsigned int f){
 raw=bytes;header=h;fault=f;acks=allowed=passed=0;
 after(&phy);assert(!locked);
}
int main(void){
 raw=0;before(&phy);assert(passed==1&&!acks);
 printf("BEFORE invalid length delivered=%u ack=%u\n",passed,acks);
 raw=1;header=0x1001;passed=0;before(&phy);assert(passed&&allowed);
 for(unsigned int n=0;n<256;n++)for(unsigned int cnt=0;cnt<8;cnt++)for(unsigned int type=0;type<32;type++){
  test(n,cnt*4096+type,0);int valid=(n==1+4*cnt);
  assert(acks==1&&passed==valid&&allowed==(valid&&type==1&&cnt!=0));
 }
 test(5,0x9001,0);assert(passed&&!allowed&&acks==1);
 board=0;test(5,0x1001,0);assert(passed&&!allowed&&acks==1);board=1;
 for(unsigned int f=1;f<=5;f++){
  test(5,0x1001,f);assert(!passed&&acks==(f!=1));
  test(5,0x1001,0);assert(passed&&acks==1&&allowed==1);
 }
 puts("PASS 65536 standard length/count/type combinations, extended exclusion, other board, 5 I/O faults and reentry");
 return 0;
}
'''
Path('rx.c').write_text(c)
