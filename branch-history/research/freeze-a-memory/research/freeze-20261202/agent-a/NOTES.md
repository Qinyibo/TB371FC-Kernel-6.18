# Agent A 离线交付说明（2026-12-02）

冻结基线：`Qinyibo/TB371FC-Kernel-Evolution` 分支 `review/offline-round1`，SHA `4cd07760643fa2b2f81080e48fafc86558267db7`。本回合核对该 SHA 仍是远端分支头，未发现前进。

工作范围：只读离线。本目录由 box 写出，**不要 push、不要开 PR、不要改冻结分支**。父 Agent 可提交到 `research/freeze-a-memory`。

本阶段主目标已转向**路线二**：在断连前留下能还原“最后进入且未退出”的内核路径的记录。内存破坏只作为候选，**不是已证实根因**。离线不得宣称 E4/E5。

## 证据等级

| 等级 | 含义 |
|---|---|
| E0 | 仅推测 |
| E1 | 源码模式或历史类比，本轮日志无对应故障栈 |
| E2 | 与多轮观察相符，但仍无自然锁死调用栈 |
| E3 | 离线可复核的强相关（触发条件/时序），仍未定位函数 |
| E4/E5 | 需真机故障栈或补丁实证，本回合禁止宣称 |

## 文件索引

| 文件 | 用途 |
|---|---|
| `TRACE-ROUTE2-DESIGN.md` | 路线二设计：为何选这些探针、如何有界/成对、如何被主机持续读取、如何避免扰动时序 |
| `TRACE-ROUTE2-PROBES.tsv` | 具体 ENTRY/EXIT 插桩点（路径、函数、行号、字段、缓冲上限） |
| `TRACE-ROUTE2-HOST-RUNBOOK.md` | 主执行端操作说明（本 Agent 不执行） |
| `scripts/route2-enable-trace.sh` | 阶段 2A：不换内核，只开有限范围 trace 事件 |
| `scripts/route2-host-drain.ps1` | 阶段 2A/2B：主机持续抽空 trace_pipe / debugfs |
| `kconfig-diag-route2.fragment` | 阶段 2B 可选诊断 config，默认不改基线 |
| `patches/0001-tb371fc-route2-bounded-ring.patch` | 可选有界环形缓冲与 debugfs（需另编，不改冻结分支） |
| `MEMORY-ROOTCAUSE.md` | 内存/DMA 审计：候选与缺口，非根因结论 |
| `MEMORY-LIFETIME-AUDIT.tsv` | 生命周期可疑点与反证 |
| `RESERVED-MEMORY-DIFF.md` | 保留内存 / splash 窗口对照 |
| `MINIMAL-STRESS-TEST.md` | 只读安全的最少压力与观察点 |
| `kconfig-diag.fragment` | 内存/锁死诊断 fragment（可选，重、勿作 2A 默认） |
| `_scratch/` | 日志摘录与源码片段，不入库巨型原始日志 |

## 关键限制

- 离线日志**没有**自然硬锁死的可还原调用栈。test-132 `kernel-kmsg.txt` 里两处 `Call trace` 是约 `105.24s` 的 `gs_close` → `tty_release`，不是锁死栈。
- test-132 将 `panic=1` 与 `sysctl.kernel.hardlockup_panic=1`（及 `softlockup_panic=1`）一起改动，**不是单变量实验**。USB/控制台断连到 Stage-1 再现约 9.77 秒的线索可以在本日志中复核，但不得写成“已证实执行了 panic()”。
- ACK 上游树 `/var/tmp/ack-61865-build/src/...` 无 `*tb371fc*` DTS 文件名；设备树来自补丁/打包树。`out/` 有 `Image`/`System.map`/`vmlinux`，本回合未用它们解码自然锁死栈（因为没有这样的栈）。
- CopyToBox 无法直接读 `D:\capture`（超出该机允许的用户主目录），摘录先拷到 `C:\Users\Administrator\agent-a-extract-20261202\` 再转入 box。
