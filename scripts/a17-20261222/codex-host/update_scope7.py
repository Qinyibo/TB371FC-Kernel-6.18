from site7 import *
owner()
edits={'live-1221-fc-r5/ANTIGRAVITY.md':[('不要抢锁、碰 D 盘、翻旧聊天或直接刷机。保留 ROLE03B、PHOTO25、只读 MEDIA32 和已修功能。','不要抢锁、碰 D 盘或翻旧聊天。机主已授权本轮 #23 按 BASELINE.md 逐项核验、实装和复测 boot_a、vendor_a，无需重复确认。保留 ROLE03B、PHOTO25 的既有修复和回退件，MEDIA32 保持只读。当前实装以 BASELINE.md 和现场回读为准。')],
'live-01a293b9-r4/NEXT-SESSION.md':[('不得直接刷机。system_a 只读','在机主本轮授权范围内通过核验后逐项实装。system_a 只读'),('先交付候选和回退验证，不按本文自动刷入。','按实际授权和当前基底验证回退，再独立实装和复测。')]}
for rel,pairs in edits.items():
    f=E/rel
    orig=f.read_bytes()
    new=orig
    for before,after in pairs:
        assert new.count(before.encode())==1
        new=new.replace(before.encode(),after.encode())
    dest=PROOF/('original-'+f.name)
    with dest.open('xb')as stream:stream.write(orig)
    assert f.read_bytes()==orig
    f.write_bytes(new)
    assert f.read_bytes()==new
    print(f.name,sha(orig),sha(new))
