from pathlib import Path
from hashlib import sha256,file_digest
import json,shutil,zipfile,os
w=Path(__file__).parent
r=Path('<PROJECT_ROOT>/live-1221-01a2965a-r6')
out=w.parent/'outputs'
def hashfile(p):
    with p.open('rb')as f:return file_digest(f,'sha256').hexdigest()
d=json.loads((r/'release-TU03.json').read_text())
p=out/d['zip']
assert hashfile(p)==d['sha256'] and p.stat().st_size==d['bytes']
finished=r/'release'
finished.mkdir(exist_ok=True)
for src in [p,p.with_suffix('.sha256')]:
    f=finished/src.name
    if not f.exists():shutil.copyfile(src,f)
    assert hashfile(src)==hashfile(f)
with zipfile.ZipFile(finished/p.name)as z:
    assert not z.testzip()
    manifest=json.loads(z.read('manifest.json'))
    assert manifest==d['manifest']
    for i in manifest['images']:
        assert sha256(z.read(i['file'])).hexdigest()==i['sha256']
    print('PROJECT_RELEASE_OK',p.name,d['sha256'],d['files'])
note=f"""# #23 · TU03 接续

正式包在 release/{p.name}，SHA-256 {d['sha256']}。以 TU03 为准。未写分区，保持 ROLE03B、PHOTO25、MEDIA32。实装仍为 AB24、SDR。独立测试已清理，双路和 17 项服务正常。

- Soong 恢复 :64 变体，Mesa 维持项目 drirc，按首次出现顺序生成 ISA 字段。带 P010 修改的 Turnip 反复从生成器构建一致。测试进程内 10 组视频、26 次回读、126 组彩色滤波和 6 组高精度硬解通过。
- SF 与 HWC 未修改对照库或程序的构建结果各自等于实装。SF 新回归在旧代码失败，改后 AOSP 合成引擎在本机两次各过 598 项。HWC 只做离线分支及 ABI 验证。旧服务、驱动、启动分区未被替换。
- AB30、GC、8 bpc 抖动三份 boot 均独立，禁止连续覆盖当作叠加。内核需实机验双路刷新、停用残留、色差、恢复和 144 Hz。保留所有现有保护。候选各自的对照与回退见包内清单及 BASELINE.md。
- 下一步须按新现场条件与授权逐项实机验证。先验证 TU03 的系统消费者，再单测 AB30，最后验证 TU03-HWC01 的 10 位 sRGB 协商及返回。不得改 system_a。PQ/HLG 的高精度映射与真 HDR 直出分开验收。缺少真实的显示色彩管线、HDR 输出元数据、已核验的面板色域与亮度曲线，不强开能力。
- AOSP 隔离图和 ACK 源码已恢复，保留 out 与失败日志。隔离树只用于单模块，不得整包。当前卡未结案。按机主最新指示聚焦 HDR，不转去投屏或性能工作。

实测索引见 tu03-verified.json、hdr-flow.json、display-verified.json、sf-abi.json、hwc-abi.json、release-TU03.json。"""
(r/'TU03.md').write_text(note,encoding='utf8',newline='\n')
