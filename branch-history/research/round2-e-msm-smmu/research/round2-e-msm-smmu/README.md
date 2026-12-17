# Round 2 方向 E：DPU / SM8250 SMMU / GMU sync_state 离线补丁清单

本目录只记录可核对的上游补丁和移植条件。没有把任何内核补丁合并进本分支，也没有安排上机。

硬锁死主因假说已由 test-145 转到物理页 / MMU 路径（见冻结提交 `940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32` 写入的 `ACK-KNOWLEDGE.md` 第 7 节）。本方向与那条假说并行，只整理显示帧完成窗口、Adreno SMMU 和 `3d6a000.gmu` 导致的 `gcc` / `gpucc` `sync_state` 挂起。下面的条目都不是已经证实的硬锁死根因修复。

## 基线

| 项 | 值 |
|---|---|
| 本仓库冻结 | `940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32`（`origin/review/offline-round1`） |
| 相对 `4cd07760` | 只超前 3 个文档提交，都写在 `ACK-KNOWLEDGE.md`：`f3e10c4355261ccfffefb440e19255888c2be1ad`、`bddee501f33933c38f5721e609238cde96471d73`、`940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32` |
| `ACK-KNOWLEDGE.md` 第 1 节的 `bc9334a` | 已过时，本目录不采用 |
| ACK 源码 | `https://android.googlesource.com/kernel/common` `c22205f6c5bc5c483d45ffd8d39340a505976a2a` |
| ACK 版本 | `Makefile`：`VERSION = 6`，`PATCHLEVEL = 18`，`SUBLEVEL = 65`。提交说明是 `Merge android17-6.18 into android17-6.18-lts`，提交者 Greg Kroah-Hartman，2026-11-26 11:05:28 +0000 |
| 与稳定版文件一致性 | `dpu_crtc.c`、`dpu_encoder.c`、`a6xx_gmu.c`、`arm-smmu-qcom.c` 与 `git.kernel.org` `stable/linux.git` 标签 `v6.18.65` 的同路径文件 sha256 相同 |

四个文件的 sha256：

| 文件 | sha256 |
|---|---|
| `drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c` | `a42232956f655009c58c5e764d553f6d61fc6be8f31e3503018f7aa51b54ac0c` |
| `drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c` | `86b928932ac86223e830a8ac57049c21761bea6d7c950d38584b402b9c254e2c` |
| `drivers/gpu/drm/msm/adreno/a6xx_gmu.c` | `80bada354207a9cab780d68db131253e1e59be1c56d8cd502c217aa9a35fe722` |
| `drivers/iommu/arm/arm-smmu/arm-smmu-qcom.c` | `327335e1a998eef77150a1b8129ac294c92623b6202f7e1c7a50184ec2b14ebe` |

Evolution 仓库本身不包含这棵 ACK 树。行号全部来自上述 commit 的只读拉取。

## 证据等级

离线材料最高写到 E3。E4 / E5 需要上机对照，本目录不使用。

| 等级 | 含义 |
|---|---|
| E1 | 邮件或上游提交文本已核对，还没有对上 ACK 6.18.65 行号 |
| E2 | ACK `c22205f6` 源码行号已核对：缺失，或已经在本树 |
| E3 | E2 再加本仓库已有日志，机制对得上。仍然不是因果实验 |

## 文件

- [PATCH-LIST.md](PATCH-LIST.md)：每条补丁的标题、作者、原提交或邮件、是否已在本树、版本、依赖、能否干净移植、风险、证据条目
- [PORTING.md](PORTING.md)：冲突、前提、与本树的差异、建议顺序、明确不移植的项

## 三块结论（摘要）

1. Michael Burch，`drm/msm/dpu: count the pending frame before kicking it off`。ACK 6.18.65 `dpu_crtc.c:1077` 仍在 `dpu_encoder_kickoff()` 之后才 `atomic_inc_return(&frame_pending)`。补丁尚未进入 Torvalds 树、`linux-6.18.y` 或 drm/msm 的该文件历史，没有 git SHA。对 6.18.65 副本 `patch --dry-run` 四段 hunk 都成功（偏移 -52 行）。证据 E2。
2. Jun Nie，`drm/msm/dpu: delete timeout timer when encoder is not busy`。`dpu_encoder.c:1566` 的“encoder 已经不忙”早退路径没有删定时器；`1587-1589` 只在清掉最后一个 busy bit 时删除。同样没有找到已合入的 git SHA。dry-run 成功（偏移 -9 行）。依赖 `95bbde1d0d079f958c0f27c94ec0e2151cb1398c`，该提交已经在本树。证据 E2。
3. `3d6a000.gmu` 让 `gcc-sm8250` / `sm8250-gpucc` 停在 `sync_state() pending` 的上游修复，是 Akhil P Oommen 2026-10-30 的八连补丁，合入 drm/msm `msm-next` 的功能提交是 `0d5461dd40f021eaec452876838a3caa440d738d`（2026-11-27）。ACK 6.18.65 没有 GMU platform driver，`a6xx_gmu_init()` 仍用 `of_find_device_by_node()`。这组不能干净移植。SM8250 的 `3da0000.iommu` / `15000000.iommu` 匹配、Adreno SMMU、PRR 关闭、stall 和 threaded IRQ 已经在本树。证据：警告机制 E3；“不是硬锁死根因”是边界声明，不是新的实验结论。

## 检索边界

核对日期 2026-12-02。检索过：

- `android.googlesource.com/kernel/common` 的 `c22205f6`
- `git.kernel.org` `torvalds/linux.git` 与 `stable/linux.git` 分支 `linux-6.18.y` 的 cgit 主题检索
- `gitlab.freedesktop.org/drm/msm` 默认分支 `msm-next`，以及 `drm/misc/kernel` 的 `drm-misc-next`
- 邮件原文镜像：`lore-kernel.gnuweeb.org`、`lore.landau.one`

`lore.kernel.org` 在本虚拟机返回 403，邮件正文改从上述镜像的 raw mbox 取得，再用 dry-run 对 ACK 副本验证。
