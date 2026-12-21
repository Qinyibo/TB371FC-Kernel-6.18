from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
import hashlib,shutil,json
w=Path(__file__).parent
out=w.parent/'outputs'
R=Path('<PROJECT_ROOT>/live-1221-01a2965a-r6')
P=Path('<PROJECT_ROOT>')
HDR=Path('<PROJECT_ROOT>/live-1221-fc-r5')/'hdr23'
old=Path('<HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6/work')
base=P/'live-01a293b9-r4/role03b/ROLE03B-a9b5dd84.img'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
assert sha(base)=='a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7'
expected={'ab30':'14d8f4fce89a77e81f1d18ecb23e01081d4cd871d715312c7971f9952d486252','gc':'78c4f58bfa067a0c2d2bed675ea7b2b4312fb132e70c5d840d612f068d18f9ac','dither':'473ce2a6ac18408b715db0b91cb4dcc9719c5fbc3ef249518720f3fc7ad0ac91'}
files={}
m={}
for tag,digest in expected.items():
    pack=R/(tag+'-pack'); ref=HDR if tag=='dither'else R/tag
    build=ref/'build'
    x=read(pack/'manifest.json');f=pack/x['file']
    assert sha(f)==digest==x['sha256'] and f.stat().st_size==x['bytes']==31666176
    assert x['base']['sha256']==sha(base) and x['roundTrip'] and x['duplicatePack'] and x['bootModules']==106 and x['vendorModules']==15 and x['crcCount']==6903
    assert x['tcpm']['sha256']=='7dfb028088f8787a8ceb2390f3da3f20485efb68a2ca43a7ec878c56b39a317b'
    assert x['buildID']['control']=='6d796a725c9275a926b50edfbbf6e5ea2dc2e498'
    assert sha(build/tag/'Image.gz')==x['patchedKernel'] and sha(build/'control/Image.gz')==x['controlKernel']
    assert (build/tag/'build-id').read_bytes()==(build/'repeat/build-id').read_bytes()
    assert (build/'control/build-id').read_bytes()==(build/'reverse/build-id').read_bytes()
    assert sha(pack/'modules.json')==x['moduleManifestSHA']
    m[tag]=x
    files[tag+'/'+f.name]=f
    for name in ['manifest.json','modules.json']:files[tag+'/'+name]=pack/name
    for stage in ['control',tag,'reverse','repeat']:
        files[tag+'/build/'+stage+'.id']=build/stage/'build-id'
    if tag=='gc':files['gc/build/owner.id']=build/'owner/build-id'
    lines=[line for line in (build/'graph.log').read_text().splitlines() if line.startswith(('PHASE','CONTROL_EXACT','GC_BUILT','AB30_BUILT','DITHER_BUILT','OWNER_BUILT','REPEAT_EXACT','REVERSE_EXACT','KERNEL_GRAPH_DONE','    Build ID:'))]
    assert all(k in lines for k in ('CONTROL_EXACT','REPEAT_EXACT','REVERSE_EXACT','KERNEL_GRAPH_DONE'))
    files[tag+'/build/validation.log']=('\n'.join(lines)+'\n').encode()
    for patch in x['patches'][3:]:
        path=(P/'native-stage1/patches' if tag=='dither' else w/'ack')/patch['patch']
        assert sha(path)==patch['hash']
        files[tag+'/'+path.name]=path
    if tag=='dither':assert sha(HDR/'boot-dither-01.img')==sha(f)
assert all(len({x[k] for x in m.values()})==1 for k in ['ramdisk','dtb','symvers','config','moduleManifestSHA','controlRaw','moduleOrder','moduleDependencies'])
for file in ('mocktest.c','mocks.py','dithertest.py'):files['tests/'+file]=w/'ack'/file
files['tests/gc-test.log']=R/'gc/mock-tests.log'
files['tests/gc-asan.log']=R/'gc/asan.log'
files['tests/dither-test.log']=R/'dither-pack/mock.log'
files['gc/build/dpu_hw_dspp.asm']=R/'gc/build/gc/gamma.asm'
for stage in ['control','ab30']:
    f=R/'ab30/build'/stage/'catalog.txt'
    assert f.read_text().count('41423330')==(2 if stage=='ab30' else 0)
    files['ab30/build/'+stage+'-catalog.txt']=f
files['README.md']="""# TB371FC · ACK 6.18.65 显示独立候选

仅供本机。三份都是从已验 ROLE03B 分别构建的完整 boot 镜像，未刷入，不能依次叠加。均未改内屏时序、DSC、亮度、ramdisk、DTB、106 个启动模块或 vendor。无一宣称面板已实现 HDR 或 10 位输出。

| 目录 | 原生改动 | 验证边界 |
|---|---|---|
| ab30 | 在 RGB 和 YUV 两个平面格式表登记已实现的线性 ABGR2101010，未改压缩格式表 | 实机原版 8 个平面均缺 AB30。候选编译后的两个表都包含该项。颜色、帧率和扫描仍待实机 |
| gc | 先修混合器与 DSPP 归属及释放，再为 SM8250 登记原厂 0x17c0 v1.8 GC，使用 DRM GAMMA_LUT，直接分对写入 1024 项，无每帧分配 | 两路刷新、停用、重放、独立通道、单及双 CTL 通过内存模拟，尚未验证硬件 |
| dither | 交接的 8 bpc 抖动补丁，重新独立打包并与原候选逐字节核对 | 在实际 ACK 函数的内存模拟中，控制值 0xaa，时间抖动关闭，16 个矩阵值全对，关闭后清零。未证明面板实效 |

## 复核与恢复

各自从 ROLE03B 对应源码重放。GC 按 0001、0002 顺序，AB30 与抖动各只有一个补丁。每份 manifest.json 包含基底、镜像、配置、DTB、模块、补丁及工具校验值。三份空打包均等于 ROLE03B，各自重复打包及反向构建逐字节一致。已核 106 个启动模块和 15 个原机 vendor 模块，共 6903 个符号 CRC。构建沿用 ACK Clang r596125、pahole v1.22、-j12 和固定构建时间。控制与候选的 pahole 都会报告原有 DW_TAG_label 提示。

源码测试在 Linux 中使用 KERNEL_SRC 指向打好 GC 补丁的 ACK 源码，运行 python3 tests/mocks.py。抖动测试的 KERNEL_SRC 指向原版，DITHER_C 指向应用该补丁的 dpu_encoder.c，运行 python3 tests/dithertest.py。测试只在内存记录写入，不访问设备寄存器。

仅在获得本轮写入授权并通过项目 BASELINE.md 的实机门禁时操作。回退镜像为 live-01a293b9-r4/role03b/ROLE03B-a9b5dd84.img，31666176 字节，SHA-256 a9b5dd84cc888509646dd934cb44cdfd60912a0a025502aaa57ba63a1d75aff7。只在同机 bootloader Fastboot 且 is-userspace=no、A 槽、容量和回退件重新核验后，按项目恢复流程使用 fastboot -s <已核验序列号> flash boot_a <ROLE03B镜像绝对路径>。任何异常保留现场，不自动重试。不要写其他分区或自动切槽。
""".encode()
dest=out/'ACK-6.18.65-HDR-candidates.zip'
with ZipFile(dest,'w')as z:
    sums=[]
    for name,p in files.items():
        b=p.read_bytes()if isinstance(p,Path)else p
        z.writestr(name,b,compress_type=ZIP_STORED if name.endswith('.img')else ZIP_DEFLATED)
        sums.append(hashlib.sha256(b).hexdigest()+'  '+name+'\n')
    z.writestr('SHA256SUMS',''.join(sums))
with ZipFile(dest)as z:
    assert not z.testzip()
    for row in z.read('SHA256SUMS').decode().splitlines():
        h,n=row.split('  ',1)
        assert hashlib.sha256(z.read(n)).hexdigest()==h
print('VERIFIED',len(files),dest.name,dest.stat().st_size,sha(dest))
