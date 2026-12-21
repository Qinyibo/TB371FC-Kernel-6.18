from pathlib import Path
import hashlib
p=Path(__file__).resolve().parent
baseline=p.parent/'BASELINE.md'
s=baseline.read_bytes()
orig=s.decode()
a='当前 boot_a 为 07-level'
b='当前 boot_a 为 NET35，31662080 B，61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce。native35-01a291a2-r3\\NET35-61f23819.img。仅更新 07 内的 ACK 内核，保留 DTB、ramdisk、全部 106 个启动模块和 UG35。实机 07 中断仍为 level。A 槽启动成功、三分区逐长度回读一致。证据见 native35-01a291a2-r3\\net-write.log。\r\n\r\n上一已验回退 boot_a 为 07-level'
assert orig.count(a)==1
old='共享网卡能枚举但外网转发未通，下列 FS48 是 vendor 回退件。'
assert orig.count(old)==1
new=orig.replace(a,b).replace(old,'UG35 与 NET35 合用，RNDIS 和 RNDIS+ADB 已通过实机 USB 网卡绑定 DNS 与 HTTPS。下列 FS48 是 vendor 回退件。')
for path,h in [(p/'NET35-61f23819.img','61f238193bbe1cc79618e0be8ce3675560b426c571d32387fc210d124be841ce'),(p.parent/'build-01a291a2-r2/images/07-level-boot.img','5a0f192a6936ac35b4cfdc439e9f6bae2b48b32bcd2cb52894e669456b0b75b0')]:
 assert hashlib.sha256(path.read_bytes()).hexdigest()==h
assert 'PASS Android and all partition digests' in (p/'net-write.log').read_text(encoding='utf-16')
for n in range(1,4):
 assert 'HTTPS verified 200' in (p/f'https-{n}.log').read_text(encoding='utf-16')
assert baseline.read_bytes()==s
baseline.write_bytes(new.encode())
assert new==baseline.read_bytes().decode()
print('PASS NET35 baseline metadata and images')
