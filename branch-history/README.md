# 旧分支迁移内容（branch-history）

本目录汇总从旧开发仓库迁移到本分支的**独有内容**；与当前主线分支完全相同的文件不再重复存储，直接在当前分支查看。

- 当前目标分支：`linux-6.18`（Linux 6.18 纯内核 bring-up 主线）
- 迁移来源：`Qinyibo/TB371FC-Kernel-Evolution`（旧源码仓）与 `Qinyibo/TB371FC-A17-ACK-Archive-20261216` 的 `c17` 分支
- 目录规则：`branch-history/<旧分支名>/<原相对路径>`，保留旧分支原始目录结构
- 机器可读索引：`INDEX.csv`（旧分支摘要）与 `FILES.csv`（逐文件清单：旧分支、迁移路径、原始路径、字节数、Git blob SHA）
- 说明：旧分支里与当前主线相同的文件不重复列出；0 个文件的旧分支表示其内容已全部包含在当前主线/公开归档中
- 说明：`release/6.18-preview-v1` 的完整 `kernel/` 上游源码树未复制（只保留项目自有的补丁、配置、脚本、文档、证据、工具）；`c17` 中已公开的 `archive-20261216/` 归档层不重复复制

## 分支摘要

| 旧分支 | 原提交 | 日期 | 独有文件数 | 大小 | 说明 |
| --- | --- | --- | ---: | ---: | --- |
| `audit/r5-618-compat-20261212` | `b7c12db7e8` | 2026-12-12 | 4 | 0.02 MB | Audit exact ColorOS R5 matrix and wrapped-key requirements against 6.18 |
| `cursor/hardware-offline-adapt-5698` | `b388615d52` | 2026-12-02 | 81 | 0.22 MB | research: add offline hardware handoff for the ACK desktop baseline |
| `exp/ack-postboot-bringup` | `f6666c432c` | 2026-12-02 | 63 | 0.27 MB | host: add the retain-after-boot pack script and refresh the snapshot contrast runner |
| `exp/ack156-hardware-qualification` | `0e3820c6f8` | 2026-12-05 | 2 | 0.10 MB | Record ADSP PAS bring-up and exact firmware lookup failure |
| `exp/android16-6.12` | `c09f2734e3` | 2026-11-20 | 29 | 0.17 MB | Pin ColorOS 16 R5 as the Android integration baseline |
| `exp/chief-scripts-20261201` | `9cb863f6a8` | 2026-12-01 | 11 | 0.08 MB | scripts: update the R108 recovery/handoff tooling used by the ACK display rounds |
| `exp/dot-182-ufs-readonly` | `56595fe178` | 2026-12-03 | 8 | 0.11 MB | Verify exact rollback inputs for all five live UFS logical partitions |
| `exp/linux618-source-rebuild` | `8ed7cacac3` | 2026-11-30 | 36 | 0.11 MB | Capture desktop evidence when Android reports boot completion |
| `exp/linux618-source-rebuild-offline-docs` | `fbfcd30dc4` | 2026-11-30 | 22 | 0.28 MB | docs: archive offline handoffs (audio, boot, reset timeline) and add host capture helper |
| `exp/native-display-6.18` | `9ae8564d2b` | 2026-11-25 | 0 | 0.00 MB | chore(firmware): add verified TB371FC Linux 6.18 hardware firmware blobs to private-blobs/firmware |
| `exp/offline-a-nmi` | `0c645427c4` | 2026-12-02 | 17 | 0.22 MB | docs(agents): require unpack-and-verify for packaged candidates |
| `exp/offline-b-framework` | `a6fad9a25d` | 2026-12-02 | 15 | 0.18 MB | docs(agents): separate observation gaps from execution failures |
| `exp/offline-c-hal` | `ff04e0441b` | 2026-12-01 | 59 | 0.45 MB | agents: update HAL-line notes |
| `exp/offline-d-evidence` | `fab15a419b` | 2026-12-01 | 59 | 0.50 MB | collector: coerce snapshot fields to float in the timebase so a text rtc no longer crashes finish() |
| `exp/offline-e-ack` | `7daa8397ec` | 2026-11-30 | 22 | 0.12 MB | Add the ACK 6.18 migration diff and risk inventory |
| `exp/sd-retained-bringup` | `58e852ea74` | 2026-12-02 | 82 | 0.20 MB | Archive the retained-TF time daemon isolation |
| `experiment/kgsl-618-vendor-test` | `d1c327b3ba` | 2026-12-12 | 137 | 4.48 MB | config: restore SECURITY_SELINUX_DEVELOP=y lost in the 4.19->6.18 jump |
| `release/6.18-preview-v1` | `a75795364c` | 2026-12-11 | 100 | 1.52 MB | fix: ignore self-referential resource manifest entry |
| `research/freeze-a-memory` | `d91c0150ef` | 2026-12-01 | 20 | 0.16 MB | research(agent-a): freeze-20261202 route-2 ENTRY/EXIT design and memory audit notes |
| `research/freeze-b-framework` | `d968b2fb50` | 2026-12-01 | 13 | 0.22 MB | research(agent-b): add freeze-20261202 Zygote/SystemServer path and reversible gates |
| `research/freeze-c-kernel` | `c86d1b56f1` | 2026-12-01 | 11 | 0.21 MB | research(agent-c): add offline round-1 kernel core, binder, and crash-kexec docs |
| `research/freeze-f-adversarial` | `b87a7e9757` | 2026-12-01 | 11 | 0.16 MB | research(agent-f): adversarial review of test-133 empty ramoops and test-132 timing |
| `research/round2-a-memtopo` | `0ed7c68421` | 2026-12-02 | 14 | 0.17 MB | research(agent-a): round2 memtopo/PASR reconcile for test-140/145 |
| `research/round2-b-userspace` | `89404f683f` | 2026-12-02 | 11 | 0.16 MB | research(agent-b): add round2 userspace convergence pre-audit |
| `research/round2-c-tlbi` | `e2980ef516` | 2026-12-02 | 13 | 0.20 MB | research(agent-c): add offline round-2 TLBI errata and log verification |
| `research/round2-e-msm-smmu` | `d0e886b22f` | 2026-12-02 | 9 | 0.15 MB | docs: inventory portable DPU, SMMU, and GMU sync_state fixes |
| `review/offline-round1` | `8f48f0aa52` | 2026-12-02 | 6 | 0.12 MB | docs: confirm test-156 touch works after user verification |
| `wip/audio-live-20261202` | `a3b8c6855f` | 2026-12-02 | 37 | 0.11 MB | host: archive the SD init contrast pack script left from the 1201 audio session |
| `wip/los23-collab-review-20261202` | `1c75ec04aa` | 2026-12-02 | 170 | 1.30 MB | scripts: archive the local test-native-los edits from the 1129 collab review |

## 目录映射

```
branch-history/
  audit/r5-618-compat-20261212/   # 原提交 b7c12db7e8，独有文件 4 个
  cursor/hardware-offline-adapt-5698/   # 原提交 b388615d52，独有文件 81 个
  exp/ack-postboot-bringup/   # 原提交 f6666c432c，独有文件 63 个
  exp/ack156-hardware-qualification/   # 原提交 0e3820c6f8，独有文件 2 个
  exp/android16-6.12/   # 原提交 c09f2734e3，独有文件 29 个
  exp/chief-scripts-20261201/   # 原提交 9cb863f6a8，独有文件 11 个
  exp/dot-182-ufs-readonly/   # 原提交 56595fe178，独有文件 8 个
  exp/linux618-source-rebuild/   # 原提交 8ed7cacac3，独有文件 36 个
  exp/linux618-source-rebuild-offline-docs/   # 原提交 fbfcd30dc4，独有文件 22 个
  exp/native-display-6.18/   # 原提交 9ae8564d2b，独有文件 0 个
  exp/offline-a-nmi/   # 原提交 0c645427c4，独有文件 17 个
  exp/offline-b-framework/   # 原提交 a6fad9a25d，独有文件 15 个
  exp/offline-c-hal/   # 原提交 ff04e0441b，独有文件 59 个
  exp/offline-d-evidence/   # 原提交 fab15a419b，独有文件 59 个
  exp/offline-e-ack/   # 原提交 7daa8397ec，独有文件 22 个
  exp/sd-retained-bringup/   # 原提交 58e852ea74，独有文件 82 个
  experiment/kgsl-618-vendor-test/   # 原提交 d1c327b3ba，独有文件 137 个
  release/6.18-preview-v1/   # 原提交 a75795364c，独有文件 100 个
  research/freeze-a-memory/   # 原提交 d91c0150ef，独有文件 20 个
  research/freeze-b-framework/   # 原提交 d968b2fb50，独有文件 13 个
  research/freeze-c-kernel/   # 原提交 c86d1b56f1，独有文件 11 个
  research/freeze-f-adversarial/   # 原提交 b87a7e9757，独有文件 11 个
  research/round2-a-memtopo/   # 原提交 0ed7c68421，独有文件 14 个
  research/round2-b-userspace/   # 原提交 89404f683f，独有文件 11 个
  research/round2-c-tlbi/   # 原提交 e2980ef516，独有文件 13 个
  research/round2-e-msm-smmu/   # 原提交 d0e886b22f，独有文件 9 个
  review/offline-round1/   # 原提交 8f48f0aa52，独有文件 6 个
  wip/audio-live-20261202/   # 原提交 a3b8c6855f，独有文件 37 个
  wip/los23-collab-review-20261202/   # 原提交 1c75ec04aa，独有文件 170 个
  README.md
  INDEX.csv
  FILES.csv
```

