# 内存回退

成功基线就是回退点：`mem=4608M` 的 test-156 recovery。

4696 或 4697 的副本任何结果都刷回这份 recovery。不要把更大的 `mem=` 留在 A 槽。

不要为了“回退”去改 UFS 里的其它分区。recovery 试验沿用现有的 A 槽 recovery 流程，写完要能回 Fastboot。
