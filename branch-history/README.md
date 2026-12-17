# 旧分支迁移内容（branch-history）

本目录汇总从旧开发仓库迁移到本分支的**独有内容**；与当前主线分支完全相同的文件不再重复存储，直接在当前分支查看。

- 当前目标分支：`main`（主分支（仓库导航与文档））
- 迁移来源：`Qinyibo/TB371FC-Kernel-Evolution`（旧源码仓）与 `Qinyibo/TB371FC-A17-ACK-Archive-20261216` 的 `c17` 分支
- 目录规则：`branch-history/<旧分支名>/<原相对路径>`，保留旧分支原始目录结构
- 机器可读索引：`INDEX.csv`（旧分支摘要）与 `FILES.csv`（逐文件清单：旧分支、迁移路径、原始路径、字节数、Git blob SHA）
- 说明：旧分支里与当前主线相同的文件不重复列出；0 个文件的旧分支表示其内容已全部包含在当前主线/公开归档中
- 说明：`release/6.18-preview-v1` 的完整 `kernel/` 上游源码树未复制（只保留项目自有的补丁、配置、脚本、文档、证据、工具）；`c17` 中已公开的 `archive-20261216/` 归档层不重复复制

## 分支摘要

| 旧分支 | 原提交 | 日期 | 独有文件数 | 大小 | 说明 |
| --- | --- | --- | ---: | ---: | --- |
| `main` | `ce84d33d32` | 2026-11-20 | 4 | 0.03 MB | Build and verify the early Qualcomm UFS driver configuration |

## 目录映射

```
branch-history/
  main/   # 原提交 ce84d33d32，独有文件 4 个
  README.md
  INDEX.csv
  FILES.csv
```

