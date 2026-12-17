# 候选补丁（不要打进冻结分支）

- `0001-tb371fc-route2-bounded-ring.patch`：阶段 2B 可选。向 ACK 6.18.65 工作树增加有界环与 debugfs。Kconfig/Makefile 的 hunk 可能需要手工落到文件末尾。挂钩点见补丁说明与 `../TRACE-ROUTE2-PROBES.tsv`。
- 禁止合并到 `review/offline-round1`、`main`、`exp/linux618-source-rebuild`。禁止强制推送。
- 阶段 2A 不需要此补丁。
