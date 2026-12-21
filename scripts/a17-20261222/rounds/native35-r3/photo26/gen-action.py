from pathlib import Path
x=Path(__file__).resolve().parent;y=x.parent/'cam26'
s=(y/'action.py').read_text()
o='95b8b7ed2fee82b208bdecc59c29748c363b96e7884ec205a4492ce989921c76';n='af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515'
f='f7bb3ce730693a2d6cfe6077b513b21189a381f8c312c7bf3966dcf82cde80be'
g='ade3a30d3e86aa6c56930937f8a3c0040fe3d83d5625fc88b883295eae1c59b4'
s=s.replace("D/'vendor-CAM26-95b8b7ed.img'","D/'vendor-PHOTO25-af1fdf65.img'")
s=s.replace("V/'images/vendor-ug35.img'","Q/'cam26/vendor-CAM26-95b8b7ed.img'")
s=s.replace(o,n).replace('ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5',o)
s=s.replace('oldlen=110538752','oldlen=110542848').replace('newlen=110542848','newlen=110546944')
s=s.replace(f,g).replace('0864845154b796e6375289798dfdddb73c54f70e649facf00e4fb8302d7a3686',f)
s=s.replace('install-95b8b7ed-once','install-af1fdf65-once').replace('restore-ed7d8520-from-twrp','restore-95b8b7ed-from-twrp').replace('.target-95b8b7ed','.target-af1fdf65')
s=s.replace("bad labels 0 diffs 3","bad labels 0 diffs 1").replace("D/'policy.log'","Q/'cam26/policy.log'").replace("D/'control.log'","D/'control-host.log'")
s=s.replace("'UG35 backup',oldlen,oldsha,'CAM26'","'CAM26 backup',oldlen,oldsha,'PHOTO25'").replace("'/tmp/cam26-'","'/tmp/photo25-'")
s=s.replace('from original UG35','from verified CAM26')
s=s.replace(" boot.verify()",""" boot.verify()
 chk('PASS 128 decision' in (D/'still-host.log').read_text() and 'PASS 256 captures' in (D/'still-host.log').read_text(),'lighting')
 chk('16 failed move positions' in (D/'focus-host.log').read_text(),'focus')""")
s=s.replace(" chk(root(u,'cat /sys/class/leds/white:torch/brightness')",''' chk(root(u,'sha256sum /vendor/etc/ueventd.rc').split()[0]=='66f16a8107b7a6d7bfad7bf0f761934babd6ef19ff98b0b741aafc4a26e4da2a','node ownership')
 chk(root(u,'sha256sum /vendor/etc/selinux/vendor_sepolicy.cil').split()[0]=='17e49bc48a9c4425fc7d3b3e9cf4908f7a3c36f307b96cd4096e521c1b47d8b2','policy')
 chk(root(u,'cat /sys/class/leds/white:torch/brightness')''')
s=s.replace("  log('TWRP requested')","  log('TWRP requested')")
s=s.replace('t=wait_tw(tag)\n guard(t,tag)','t=wait_tw(tag)\n guard(t,tag)')
s=s.replace('started<84:','started<105:')
assert s.count("of='+target")==1 and s.count('vendor-PHOTO25-')==1
(x/'action.py').write_bytes(s.encode())
(x/'flash-plan.md').write_text("""# PHOTO25 验证与回退

仅更新当前 A 槽 vendor_a 的相机服务，不写其它分区。LED26、灯节点上限 50 mA、ueventd、SELinux、USB 和充电原样保留。无自动拍摄、录音、录像或点灯。

| 项目 | 长度 | SHA-256 |
|---|---:|---|
| 原件及回退 CAM26 | 110542848 | """+o+""" |
| 候选 PHOTO25 | 110546944 | """+n+""" |

Vendor 仅一个文件差异。相机服务在原源码上包含拍照与对焦两个可分离补丁，分别通过离线测试。已验空包一致、重复构建及打包一致、依赖、对齐和全部 696 个节点。原系统与启动镜像回读仍须匹配。先保留失败现场，禁止自动重试。仅明确决定回退时，核实原机、A 槽、安全条件和授权后手动进入 TWRP，在本机执行下方命令。命令仅处理此前已完整写入并校验的 PHOTO25。

```powershell
Set-Location '<PROJECT_ROOT>\\native35-01a291a2-r3'
python.exe -B -u .\\photo26\\action.py restore-95b8b7ed-from-twrp
```
""".replace('\\`','`'),encoding='utf8')
