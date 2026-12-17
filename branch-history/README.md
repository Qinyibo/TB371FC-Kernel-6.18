# 旧分支迁移内容（branch-history）

本目录汇总从旧开发仓库迁移到本分支的**独有内容**；与当前主线分支完全相同的文件不再重复存储，直接在当前分支查看。

- 当前目标分支：`android-17`（Android 17 QPR2 + ACK 6.18.65 主线）
- 迁移来源：`Qinyibo/TB371FC-Kernel-Evolution`（旧源码仓）与 `Qinyibo/TB371FC-A17-ACK-Archive-20261216` 的 `c17` 分支
- 目录规则：`branch-history/<旧分支名>/<原相对路径>`，保留旧分支原始目录结构
- 机器可读索引：`INDEX.csv`（旧分支摘要）与 `FILES.csv`（逐文件清单：旧分支、迁移路径、原始路径、字节数、Git blob SHA）
- 说明：旧分支里与当前主线相同的文件不重复列出；0 个文件的旧分支表示其内容已全部包含在当前主线/公开归档中
- 说明：`release/6.18-preview-v1` 的完整 `kernel/` 上游源码树未复制（只保留项目自有的补丁、配置、脚本、文档、证据、工具）；`c17` 中已公开的 `archive-20261216/` 归档层不重复复制

## 分支摘要

| 旧分支 | 原提交 | 日期 | 独有文件数 | 大小 | 说明 |
| --- | --- | --- | ---: | ---: | --- |
| `c17` | `74cdc79b4` | 2026-12-17 | 226 | 4.31 MB | c17: promote sustained low-OPP UFS load on TB371FC after two polls |
| `codex/coloros17-port` | `8e4a83326b` | 2026-12-12 | 263 | 3.89 MB | os: integrate TB371FC ColorOS 17 M1 through M4.1 port and handoff |
| `codex/third-party-os-base` | `4019707736` | 2026-12-12 | 186 | 3.58 MB | docs: fill in the tested LOS packer commit reference |
| `collab/aosp17-qpr2-offline-prep` | `c084dc7f08` | 2026-12-08 | 13 | 0.22 MB | tb371fc: add Linux 6.18.65 + AOSP 17 QPR2 8GB memory tuning guide and audit script |
| `exp/a17-qpr2-batch3` | `06eacc8496` | 2026-12-16 | 0 | 0.00 MB | a17: enable native 64-bit mediaserver for TB371FC |
| `exp/a17-qpr2-sprint` | `b34227b76f` | 2026-12-11 | 10 | 0.12 MB | tb371fc: verify guarded QSEECOM module loads from boot ramdisk |
| `local/tb371fc-sync-20261207-candidate` | `8ed2dc77e9` | 2026-12-07 | 12 | 0.15 MB | Fix Qualcomm PD hard-reset signaling and stage V7 charging recovery |

## 目录映射

```
branch-history/
  c17/   # 原提交 74cdc79b4，独有文件 226 个
  codex/coloros17-port/   # 原提交 8e4a83326b，独有文件 263 个
  codex/third-party-os-base/   # 原提交 4019707736，独有文件 186 个
  collab/aosp17-qpr2-offline-prep/   # 原提交 c084dc7f08，独有文件 13 个
  exp/a17-qpr2-batch3/   # 原提交 06eacc8496，独有文件 0 个
  exp/a17-qpr2-sprint/   # 原提交 b34227b76f，独有文件 10 个
  local/tb371fc-sync-20261207-candidate/   # 原提交 8ed2dc77e9，独有文件 12 个
  README.md
  INDEX.csv
  FILES.csv
```

