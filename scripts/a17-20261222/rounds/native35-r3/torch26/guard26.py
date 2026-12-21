"""Generate a single-target host command from the existing reviewed USB/TLS and fastboot gates."""
from pathlib import Path
D=Path(__file__).resolve().parent;Q=D.parent
old='0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6'
new='3b01574305cb4ac1ed22db7727eb672518169d4f606aeebf551325d344da610a'
src=(Q/'bc12-device.py').read_text()
head=src[src.index('from pathlib'):src.index('old=Q/')]
middle=src[src.index("vend='"):src.index("host=Q/")]
tail=src[src.index('def livecheck('):].replace('7731 if post else 7730','7731').replace('write-0fc4c1ba-once','write-3b015743-once')
core=r'''
host=Q/'torch26'
old=Q/'BC12-0fc4c1ba.img'
new=host/'LED26-3b015743.img'
h0='0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6'
h1='3b01574305cb4ac1ed22db7727eb672518169d4f606aeebf551325d344da610a'
ids0=ids1.copy()
attempt=host/'.attempt-3b015743'
tagfile=host/'.target-3b015743'
def verify():
 a=old.read_bytes();b=new.read_bytes()
 chk(sha(a)==h0 and sha(b)==h1 and len(a)==len(b)==31666176,'images')
 A,B=parse(a),parse(b)
 for fld in ('kernel','ramdisk','second','recovery_dtbo'):chk(A[fld]==B[fld],'scope '+fld)
 chk(sha(A['dtb'])=='9d059e3dc4bbb8645341c639d5ca33601f747a7da1563cb2c21e84081e90bc16' and sha(B['dtb'])=='4f6958cfef113d16310ff01191e912fa6472f880b164a88f3df8b3079d87bc69','DTB')
 chk(a[:576]==b[:576] and a[596:1648]==b[596:1648] and a[1652:4096]==b[1652:4096],'metadata')
 chk(sha(zlib.decompress(B['kernel'],31))=='999f24c8314b1eae4907b9285cd9e67146950ac2e509ade1a5b1a03799993ebc','kernel')
 chk(sha((host/'26-static.dtb').read_bytes())==sha(B['dtb']),'compiled output')
 z=(host/'check.log').read_text()
 chk('PASS every remaining property' in z and '4 negatives rejected' in z and 'PASS boot empty' in z and h1 in z,'offline verification')
 chk('6902 CRC checks, no mismatches' in (Q/'attach-pack.log').read_text(),'module baseline')
 log('base/rollback',len(a),h0)
 log('candidate',len(b),h1,'only DTB, PMIC5 torch default off and 50mA')
def inspectled(u,post):
 f=root(u,'cd /sys/firmware/devicetree/base/soc@0/spmi@c440000; if [ -e pmic@4/led-controller@d300 ];then echo old_present;else echo old_absent;fi; cat pmic@5/led-controller@d300/led-0/function | tr -d "\\\\000"; echo; cat pmic@5/led-controller@d300/led-0/default-state | tr -d "\\\\000"; echo; od -An -tx1 pmic@5/led-controller@d300/led-0/led-max-microamp; readlink -f /sys/class/leds/white:torch/device; readlink -f /sys/class/leds/white:torch/device/driver')
 log('probe-only',f)
 lines=f.replace('\0','').splitlines()
 chk(lines[0]==('old_absent' if post else 'old_present'),'old target')
 chk('torch' in lines and 'off' in lines and '00 00 c3 50' in f,'torch properties')
 chk('0-05/c440000.spmi:pmic@5:led-controller@d300' in f and 'drivers/tb371fc-torch-led' in f,'torch driver')
 text=root(u,'dmesg | grep -Ei "led-controller@d300|tb371fc.*torch|OF: overlay: WARNING" | tail -18')
 log(text)
 if post:
  chk('pmic@4:led-controller@d300' not in text and 'applied pmic@5' not in text and 'pmic@4/compatible' not in text and 'pmic@4/reg' not in text,'stale overlay')
  chk('type=0x18 subtype=0x04' in text and 'max=50mA' in text,'probe')
  log('PASS static PMIC5 only; no lamp test')
'''
tail=tail.replace(" hals(u)\n"," hals(u)\n inspectled(u,post)\n")
assert tail.count("'flash','boot_a'")==1 and 'flash','boot only'
(Q/'device26.py').write_text(head+middle+core+tail)
plan=(Q/'attach/flash-plan.md').read_text()
rollback=plan[plan.index('## 仅在明确决定回退后执行'):].replace('NET35-61f23819.img','BC12-0fc4c1ba.img').replace('NET35','BC12').replace('31662080','31666176').replace('61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce',old).replace('attach/.target-0fc4c1ba','torch26/.target-3b015743').replace('attach/.manual-rollback-once','torch26/.manual-rollback-once')
(D/'flash-plan.md').write_text('# 26 单次上机与回退\n\n机主在场，允许重启验证，禁止点灯和启动相机。只更新当前原机 boot_a。两包均为 31,666,176 B。\n\n- 基底及回退件 BC12-0fc4c1ba.img 的 SHA-256 为 '+old+'。\n- 候选 torch26/LED26-3b015743.img 的 SHA-256 为 '+new+'。\n- 唯一变更为内嵌 DTB。基础树旧 d300 子节点移除，保留 @4 父节点，将已实装的 @5 放入静态树。保留默认关闭与 50 mA。对照动态叠加后所有其余节点属性完全相同，原内核、ramdisk 及 106 个模块未变。原高电平触发、充电、UG35 和 MEDIA32 均原样保留。\n\n'+rollback,encoding='utf8')
