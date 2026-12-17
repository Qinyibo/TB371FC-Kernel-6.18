# 附加研究线 · 完整内存（只审计）

成功桌面靠 `mem=4608M`，截止在 `0x1cdbf8fff`，比 test-146 日志里的 `0x1d3418000` 低大约 88 MiB。本目录不恢复 8 GiB，不修改这条成功 cmdline。

原厂可用内存约 7.17 GiB（`7702966272` 字节），不是整数 8 GiB。营销上的 8 GB 和这台机器的 usable 不是同一个数。

| 交付 | 状态 |
|---|---|
| 审计文档 | 对照 test-140/145/146/147/148 和 `origin/research/round2-a-memtopo` @ `0ed7c68` |
| `scripts/mem_cap_math.py` | 静态检查通过。给出 4696M / 4697M，拒绝 8192 |
| `scripts/audit-readonly.sh` | 静态检查通过。只读，看到的不是 `mem=4608M` 就退出 |
| 恢复全内存的补丁 | 没有 |
