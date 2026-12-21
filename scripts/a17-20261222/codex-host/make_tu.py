from review_tu import *
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
from io import BytesIO
import subprocess as sp
out.mkdir(exist_ok=True)
v=R/'vendor/vendor-TU02-494a990f.img'
assert v.stat().st_size==110546944 and sha(v)=='494a990f95ada46ec6b32430a5eb18fd1851e4b4457476808a90197e0f370841'
base=Path('<PROJECT_ROOT>/native35-01a291a2-r3/photo26')/'vendor-PHOTO25-af1fdf65.img'
assert base.stat().st_size==110546944 and sha(base)=='af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515'
data,summary,pixels=review()
test=read(R/'hdr02-1797821776010659800.json')
assert test['meta']['driver']==summary['elf'][2]['sha256'] and test['meta']['apk']==sha(W/'apk/hdr02/instrument.apk')
with ZipFile(W/'apk/hdr02/instrument.apk') as a:
    assert a.read('assets/driver/vulkan.freedreno.so')==(W/'tu02.so').read_bytes()
    assert a.read('lib/arm64-v8a/libcolor.so')==(W/'probe/libcolor.so').read_bytes()
    assert not a.testzip()
assert sha(R/'turnip-p010.patch')==sha(W/'driver.patch')
for a,b in [(W/'driver.patch',OLD/'base'),(W/'soong.patch',W.parent/'work')]:
    if a.name=='soong.patch':continue
    sp.run(['git','apply','--check',a],cwd=b,check=True)
def scrub(d):
    return {k:v for k,v in d.items() if k in ['meta','start','original','runs','end','removed','volume','endLevel']}
def m(data):return (json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode()
def zipped(path,files):
    with ZipFile(path,'w') as z:
        sums=[]
        for name,content in files.items():
            b=content.read_bytes() if isinstance(content,Path) else content
            if isinstance(b,str):b=b.encode()
            z.writestr(name,b,compress_type=ZIP_STORED if name.endswith(('.img','.mp4','.apk','.zip')) else ZIP_DEFLATED)
            sums.append(hashlib.sha256(b).hexdigest()+'  '+name+'\n')
        z.writestr('SHA256SUMS',''.join(sums))
    with ZipFile(path) as z:
        assert not z.testzip()
        for row in z.read('SHA256SUMS').decode().splitlines():
            h,n=row.split('  ',1)
            assert hashlib.sha256(z.read(n)).hexdigest()==h
    print(path.name,path.stat().st_size,sha(path))
note="""# TB371FC · TU02 原生 P010

本包用于本机离线开发。没有自动刷写或改系统设置的脚本。原机仍为 ROLE03B、PHOTO25 和 MEDIA32。仅在测试进程加载过新 Vulkan 库。

## 已验证

- 使用原版 video4.apk 和同签名的测试 instrumentation，在相同启动中切换实装、TU02、实装。每次使用新进程，检查驱动卸载记录与 APK 可执行映射。实装两次均为 8192 个透明像素。TU02 的 10 组视频共 26 次回读全部为 8192 个不透明像素，无亮度倒退，NV12 正常。
- 63 组 GPU 测量覆盖最优布局、线性布局和 Android 硬件缓冲。BT.709 和 BT.2020、全幅与限幅、亮度和交错 UV、最近邻与线性过滤、横纵两轴色度位置均有记录。1024 码值全分开。另 63 组将亮度与色度滤波器分开配置，在亮度像素中心的输出与第一组逐字节相同。三条路径的浮点数据相同。最近邻最大绝对误差 1.23×10⁻⁷ 以内，线性过滤 0.001050 以内。仅线性 DRM 修饰符，未打开 P010 UBWC。
- 硬解主测包含 1000、4000 尼特标称 PQ 和 HLG。直接读取同传递函数下 RGBA_F16 和 RGBA_1010102 均保留 64 级。8 位 sRGB 回读还经过色调映射与量化，级数不能视作面板输出。内屏当前仍是 SDR。
- 原始 Mesa 提交 3881e3b53fbc3c8ffe3cc2e595f89014a8dca17d。重建的未改版比实装少 8 字节，2157 个导入、4 个导出和 12 个依赖相同，实机缺陷相同。各自 Build ID 见 evidence/summary.json。不能据此宣称实装与重建版完全同源。
- 失败轮次留在项目现场。早期测试遇到测试进程私有 API 访问、旧映射残留判据、二进制回传转换等问题，已用平台测试命令、卸载日志加新可执行映射以及双端哈希复核。未改全局隐藏 API 策略。

## 构建与复验

在完整、已配置本机目标的 Android 17 QPR2 构建树操作。将两个补丁分别应用于 build/soong 与 external/mesa3d。保留产品中的 vulkan.freedreno:64。不要用隔离调试树打整机包。

~~~sh
git -C build/soong apply --check /path/to/0001-soong-package-bitness.patch
git -C build/soong apply /path/to/0001-soong-package-bitness.patch
git -C external/mesa3d apply --check /path/to/0002-turnip-p010.patch
git -C external/mesa3d apply /path/to/0002-turnip-p010.patch
(cd build/soong && go test ./android/...)
SOONG_ONLY=true build/soong/bin/build_sdk build '{"targets":["-j4","out/target/product/tb371fc/vendor/lib64/hw/vulkan.freedreno.so"]}'
~~~

实际单模块测试使用隔离图，已恢复原始源码。隔离图沿用了交接的指纹安装规则与产品特征临时修正，只用于单模块，未从该树生成 vendor。源码回退按相反顺序用 git apply -R。Soong 补丁针对变体解析，整机产品打包未验。

## 仅测试进程加载

仅在设备授权、同机已确认、屏幕无密码且静音、两个测试包均不存在时使用。不要覆盖已装包。测试 APK 无网络、相机、音频或存储权限。令 T 为本次连接的 USB transport_id。命令中的私有 API 测试选项只作用于这次 instrumentation。

~~~sh
adb -t "$T" install --user 0 -t tests/video4.apk
adb -t "$T" install --user 0 -t tests/tu02-check.apk
adb -t "$T" shell am instrument --user 0 --no-hidden-api-checks -e route 7 -e clip 0 -e driver test org.example.tucheck.r6/.DriverRun
adb -t "$T" shell logcat -d --pid="$(adb -t "$T" shell pidof org.example.tbvideo.r5)" -s VideoRoute:I TurnipRun:I vulkan:D -v raw
~~~

看到 FINISHED 才计入结果。driver 取 builtin 可复现系统库对照。按 03、00、01、02、73、70、71、72、83、81 逐项复测，首位为 route，次位为 clip。53、54、55 测高亮片源，等待 HDR_END。93 测 GPU 彩色向量，等待 COLOR_END。离线复算用 python tests/pixels.py evidence/rgba.bin。测试结束只卸载本次安装的 org.example.tucheck.r6 和 org.example.tbvideo.r5，系统驱动不变。证据中的原品红长轮采用 kms01 版 instrumentation，扩展高亮与格式枚举采用本包的 hdr02 版，内置 TU02 库相同。

## vendor 候选

vendor-TU02-494a990f.img 仅替换 PHOTO25 的 lib64/hw/vulkan.freedreno.so。长度 110546944 字节，空打包、重复打包、重新挂载核验和 fsck 通过。696 个节点中仅文件内容一处变化，权限、属主、标签、相机、USB、fstab、VINTF 和策略保持基底。实机系统级验收未完成。

回退件为项目 native35-01a291a2-r3/photo26/vendor-PHOTO25-af1fdf65.img，SHA-256 af1fdf659224e64e629b74c7c00233f29e1a9e31fdccccd307c10d9c639a6515。实际写入或回退须重新满足 BASELINE.md 全部门禁和本次明确授权，仅同机 TWRP 的 vendor_a。禁止自动重刷、切槽、改 system_a 或对厂商镜像执行 fastboot flash。
"""
files={'README.md':note,'patches/0001-soong-package-bitness.patch':W/'soong.patch','patches/0002-turnip-p010.patch':W/'driver.patch',
'lib64/hw/vulkan.freedreno.so':W/'tu02.so','Mesa-LICENSE':W/'Mesa-LICENSE','tests/video4.apk':H/'video4.apk','tests/video4-source.zip':H/'video4-source.zip',
'tests/tu02-check.apk':W/'apk/hdr02/instrument.apk','tests/pixels.py':W/'pixels.py','tests/media/levels.json':W/'probe/media/levels.json','evidence/summary.json':R/'tu02-verified.json','evidence/gpu.json':R/'tu02-gpu-cases.json','evidence/rgba.bin':pixels,'evidence/driver-aba.json':m(scrub(data)),'evidence/highlights.json':m(scrub(test)),'evidence/vendor-tree.log':R/'vendor/vendor-tree.log','evidence/vendor.sha256':R/'vendor/SHA256SUMS','pack/vendor.sh':W/'vendor.sh','pack/vendor-tree.py':Path('<PROJECT_ROOT>')/'build-01a291a2-r2/vendor-tree.py'}
for s in ['sdk01.log','tu02.log','reverse01.log','repeat02.log','sdkp010.log','archtest02.log']:
    files['evidence/'+s]=R/s
for p in (W/'probe').iterdir():
    if p.suffix in ['.c','.java','.xml','.comp','.sh']:files['tests/source/'+p.name]=p
files['tests/source/build-instructions.txt']='Compile color.comp with glslangValidator -V -o color.h --vn color_spv color.comp. Use NDK r30 and build.sh for the native component. Compile the Java sources against SDK 35. Package assets/driver/vulkan.freedreno.so, lib/arm64-v8a/libcolor.so and the three additional MP4 assets from tu02-check.apk uncompressed. zipalign -P 16, then sign both test applications with the same development certificate. Do not distribute private signing keys.\n'
for f in ['soong.patch','driver.patch','sf.patch','target.patch']:
    if f in ['soong.patch','driver.patch']:shutil.copyfile(W/f,R/f)
mixed,_,(px,logs)=collect(R/'mixed01-1797824521706878200.json')
assert 'CHROMA_FILTER independent=1 luma=opposite' in logs and px.read_bytes()==pixels.read_bytes()
assert sha(W/'apk/mixed01/instrument.apk')==mixed['meta']['apk']
summary['observations'].update(separateReconstructionFiltersTested=True,additionalSeparateFilterCases=63,separateFilterSamplePositions='luma texel centers')
save(R/'tu02-verified.json',summary)
files['tests/mixed-filter.apk']=W/'apk/mixed01/instrument.apk'
files['tests/source/mixed-filter.patch']=W/'mixed/change.patch'
files['evidence/mixed-filter.json']=m(scrub(mixed))
files['README.md']+='\n混合过滤复验使用 mixed-filter.apk 替换本包的测试 instrumentation，卸载旧测试包后重新安装同一视频探针及该测试包，只运行 93。两套测试不同时安装。\n'
zipped(out/'Turnip-P010-TU02.zip',files)
p=out/v.name
if not p.exists():shutil.copyfile(v,p)
assert sha(p)==sha(v)
print(p.name,sha(p))
