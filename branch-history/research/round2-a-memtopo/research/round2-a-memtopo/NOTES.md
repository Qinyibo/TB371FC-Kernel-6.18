# 证据等级、限制与阻塞

时间：2026-12-02，报告时区 Asia/Shanghai（CST, UTC+8）。
冻结 SHA：`940efa9d5d4163015e8dab2f9ab87f1dfbc1ff32`（核对该日 `origin/review/offline-round1` 头，当时未再前进）。从 `4cd07760` 到此 SHA 确为 3 个文档提交，均改 `ACK-KNOWLEDGE.md`。第 1 节过时的 `bc9334a` 已忽略。

本目录只写在 box：`/workspace/research/round2-a-memtopo/`。按任务要求 **未 push、未开 PR、未改冻结分支**。父 Agent 可从该 SHA 再建 `research/round2-a-memtopo` 并提交这些文件。

## 1. 证据等级（本轮自用，离线不得自称 E4/E5）

| 等级 | 含义 |
|---|---|
| E0 | 无直接材料，或只有未经核实的外推 |
| E1 | 机制上说得通，但缺关键日志/地址，或只有单源间接线索 |
| E2 | 多源一致或强对照，仍存在合理替代解释或缺口（例如缺块基址、缺 PFN） |
| E3 | 本轮直接从冻结仓库或指定原始日志核对到的事实（时间戳、SHA、银行边界、原句） |
| E4/E5 | 禁用 |

“假说成立”最高 E2。“某句日志存在/某地址在 Early memory 中”可以 E3。根因不能用 E3 宣布。

## 2. 本轮实际读过的材料

### 仓库（cursor-github，ref=`940efa9d…`）

- `ACK-KNOWLEDGE.md`（含 test-140/145 轮次记录）
- `host-work/outputs-raw/tb371fc-linux618-tianma-20261128/memory-audit.json` 与 adreno 副本（相同）
- `evidence/los23/local-test-017-l3/reserved-memory-audit.txt`
- `scripts/prepare-tb371fc-kexec-memory.py`
- 递归树检索（确认无 `r108-iomem.txt` / `r108-runtime.dtb` / `*kexec-memory.dtsi`）
- `host-work/outputs-raw/tb371fc-recovery-handoff/2026-11-21-stage1-serial.log`（短日志，无 6075MB/mem-offline 细节）
- `configs/tb371fc-ack61865-test121b.config`：尝试全文拉取，返回被截断（仅文件头约 6.5 KiB），未能检索 `CONFIG_QCOM_MEM_OFFLINE`

未 clone 仓库到 box 或用户电脑，未启动 CloudAgent。

### 主机日志（PC-20261110AJFF，`machineId=3ac47cff-bd4a-41ca-af50-fe719bf9ae5f`，只读 Shell）

目录是带后缀的，不是 `test-140` 而是 `test-140-mem5g` 等。已读：

- `D:\capture\test-140-mem5g\`：`pre185-verify.txt`（全文要点 + Early memory + iomem 高端）、`console-cdc.txt`（定向 findstr）、`kernel-kmsg.txt`（Zone / zygote / 版本）、`SHA256SUMS`、`timebase.json`
- `D:\capture\test-140-mem5g-aux\run-manifest.json`
- `D:\capture\test-145-memsweep-tlb\`：`phase1a-memsweep.txt`（全文）、`pre185-verify.txt`、`console-cdc.txt`（RESCUE/CRUMB/6075/mem-offline/尾部 Stage-1）、`kernel-kmsg.txt`（OF reserved、Early memory、Zone、Memory、zygote 起停）、`events.jsonl`（采集事件，非实验脚本逐条）、`SHA256SUMS`、`timebase.json`
- `D:\capture\test-145-memsweep-tlb-aux\run-manifest.json`

只列出名称、未深读内容：`test-132-clean-cmdline-panic` … `test-139`、`test-141`…`test-144` 及其 aux/img。明确 **未打开** `D:\capture\test-146-pfn-probe` 与 `test-146-pfn-probe-aux`。未全盘扫描 `D:\` 或 `/mnt/d`。

`CopyToBox` 因 `D:\capture` 不在用户主目录可达范围失败，已改用只读 Shell 摘录；未在用户盘创建中转目录或改任何文件。

## 3. 限制与缺口

- 4.19 `Early memory node ranges`、4.19 Zone 行、4.19 CMA 基址、`OVERLAP DETECTED` 的双方地址：CDC 没有。
- 4.19 动态 shared-dma-pool 只有节点名，没有 reg。无法判断这些页是否被 6.18 算进 buddy。
- 仓库无 r108 iomem/DTB 原件；高端洞所有者为 E0。
- test-145 无 `/proc/iomem`（pre185 未采集），无 PFN。第 8 块物理范围未知。
- 6.18 kconfig 全文未拿到；mem-offline 编译开关未核。
- test-131 “排除 vendor HAL PASR”本轮未重读原日志，只在 `PASR-MEM-OFFLINE.md` 标为 E2 待复核。
- test-140 无 RESCUE，与 test-145 不能做函数级同一路径证明。
- 第一轮未采信其他 Agent 的结论成文；仅用其文档里提到的 `memory-audit.json` **路径** 去冻结仓库独立读取原件。

## 4. 阻塞

- 真机在跑 test-146，禁止 ADB/Fastboot/打断，本轮遵守。
- 若要关闭“第 8 块落在哪段物理内存 / 是否 ZONE_NORMAL 高端优先”这两个缺口，需要 **已结束的** pfn-probe 日志或等价采集，而不是猜测。
- 若要关闭 4.19 动态池与 CMA 基址，需要 runtime DTB/`fdtget` 或 Stage-1 更完整的 reserved 地址转储；这些文件不在冻结树里。
- 父 Agent 提交时请从冻结 SHA 新建 `research/round2-a-memtopo`，不要 force-push，不要开 PR。
