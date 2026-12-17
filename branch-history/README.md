# 旧分支迁移内容（branch-history）

本目录汇总从旧开发仓库迁移到本分支的**独有内容**；与当前主线分支完全相同的文件不再重复存储，直接在当前分支查看。

- 当前目标分支：`android-16`（Android 16 / LineageOS 23 + ACK 6.18.65 主线）
- 迁移来源：`Qinyibo/TB371FC-Kernel-Evolution`（旧源码仓）与 `Qinyibo/TB371FC-A17-ACK-Archive-20261216` 的 `c17` 分支
- 目录规则：`branch-history/<旧分支名>/<原相对路径>`，保留旧分支原始目录结构
- 机器可读索引：`INDEX.csv`（旧分支摘要）与 `FILES.csv`（逐文件清单：旧分支、迁移路径、原始路径、字节数、Git blob SHA）
- 说明：旧分支里与当前主线相同的文件不重复列出；0 个文件的旧分支表示其内容已全部包含在当前主线/公开归档中
- 说明：`release/6.18-preview-v1` 的完整 `kernel/` 上游源码树未复制（只保留项目自有的补丁、配置、脚本、文档、证据、工具）；`c17` 中已公开的 `archive-20261216/` 归档层不重复复制

## 分支摘要

| 旧分支 | 原提交 | 日期 | 独有文件数 | 大小 | 说明 |
| --- | --- | --- | ---: | ---: | --- |
| `collab/ack618-usb-bugfix` | `979d8de228` | 2026-12-12 | 0 | 0.00 MB | docs: record final acceptance recovery evidence |
| `collab/camera-native` | `7061bc2cc9` | 2026-12-06 | 2 | 0.11 MB | Report TB371FC hardware USB power and live battery transitions |
| `collab/camera-reproduction-20261206` | `ef97d2f898` | 2026-12-06 | 1 | 0.11 MB | camera: publish reproducible TB371FC dual camera bring-up and tuning |
| `collab/integrate-618-batch1` | `c489a69b56` | 2026-12-08 | 7 | 0.27 MB | pack: drop duplicated SMB1396/PS5169/CTN730 I2C enable block |
| `collab/integrate-618-batch2` | `bff9ec2d6a` | 2026-12-08 | 7 | 0.28 MB | batch2: integrate four-QS TFA9894 speakers, WCD938x AMIC1, snd-usb-audio and fuse.ko into pack-ack618-ufs-cloud.sh |
| `collab/integrate-618-batch3` | `b8ad652cc3` | 2026-12-08 | 1 | 0.01 MB | batch3: rebuild tb371fc_qseecom_compat.ko with the /dev/ion heap 27/19 guard |
| `collab/integrated-qs` | `46845ab511` | 2026-12-06 | 2 | 0.03 MB | audio(tb371fc): wire a guarded QS TDM pinmux diagnostic into UFS packaging |
| `collab/qs-standalone` | `a470c4e733` | 2026-12-06 | 0 | 0.00 MB | evidence(audio): record accepted ten-second solo music on each QS amplifier |
| `collab/sync-audit-20261208` | `b6b2262ecc` | 2026-12-08 | 8 | 0.22 MB | docs: add batch 3 read-only dry run for Gemini review |
| `collab/tb371fc-bringup-20261207` | `e9d7367bc6` | 2026-12-07 | 5 | 0.19 MB | bringup-20261207: remove legacy zz_tb371fc_unavailable_front.xml so apps see camera.front |
| `collab/tb371fc-sync-20261206` | `7bc67bc3c7` | 2026-12-06 | 3 | 0.12 MB | tb371fc: add zero-network offline fast-coldboot fixer script for collaborators |
| `collab/twrp-pstore-readback` | `b4129da45f` | 2026-12-04 | 536 | 3.97 MB | Record TB371FC cloud pseudo-NMI build handoff |
| `collab/ufs-native-281` | `c6b4d86c89` | 2026-12-05 | 0 | 0.00 MB | evidence(audio): verify four QS speakers audibly in sequential test |

## 目录映射

```
branch-history/
  collab/ack618-usb-bugfix/   # 原提交 979d8de228，独有文件 0 个
  collab/camera-native/   # 原提交 7061bc2cc9，独有文件 2 个
  collab/camera-reproduction-20261206/   # 原提交 ef97d2f898，独有文件 1 个
  collab/integrate-618-batch1/   # 原提交 c489a69b56，独有文件 7 个
  collab/integrate-618-batch2/   # 原提交 bff9ec2d6a，独有文件 7 个
  collab/integrate-618-batch3/   # 原提交 b8ad652cc3，独有文件 1 个
  collab/integrated-qs/   # 原提交 46845ab511，独有文件 2 个
  collab/qs-standalone/   # 原提交 a470c4e733，独有文件 0 个
  collab/sync-audit-20261208/   # 原提交 b6b2262ecc，独有文件 8 个
  collab/tb371fc-bringup-20261207/   # 原提交 e9d7367bc6，独有文件 5 个
  collab/tb371fc-sync-20261206/   # 原提交 7bc67bc3c7，独有文件 3 个
  collab/twrp-pstore-readback/   # 原提交 b4129da45f，独有文件 536 个
  collab/ufs-native-281/   # 原提交 c6b4d86c89，独有文件 0 个
  README.md
  INDEX.csv
  FILES.csv
```

