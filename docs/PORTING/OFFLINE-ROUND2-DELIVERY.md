# 离线研发第二轮交付（2026-11-30 · Round 2）

对应用户转达的 ChatGPT 第二轮审查意见（5 个任务）。
**全程离线**：无 ADB / Fastboot / 串口 / 刷写 / 重启 / 设备属性修改。

---

## 1. 分支与 HEAD

| 分支 | HEAD | 本轮提交（自基线 `965d0c2` 起） |
|---|---|---|
| `exp/offline-a-nmi` | `9c7919e` | `79f9491` → `29bb88f` → `25763d6` → `9c7919e` |
| `exp/offline-b-framework` | `ccb55c1` | `8db2665` → `ccb55c1` |
| `exp/offline-c-hal` | `a76de96` | `4c707f8` → `144814f` → `a76de96` |
| `exp/offline-d-evidence` | `925b92d` | `a2cab68` → `5aeff18` → `925b92d` |
| `review/offline-round1` | `33b68ab` | `4783f38` → `33b68ab`（审查报告，含 Round 2 修订记录） |

全部已 push，远程 HEAD 与本地一致。

## 2. 修改文件清单

### A · `exp/offline-a-nmi`
- `NMI-RESET-ANALYSIS.md`（379→约 390 行；§5-P1 重写、§8 补录）
- `host-work/session-helpers/2026-11-28-codex/los23-local/los23-nmi-positive-control.sh`（重写）
- `host-work/session-helpers/2026-11-28-codex/los23-local/los23-nmi-positive-control-test.sh`（新增，主机侧模拟）
- `host-work/session-helpers/2026-11-28-codex/los23-local/los23-build-memfd-nmi.sh`（`--enable TEST_LOCKUP`）
- `docs/PORTING/10-PROGRESS.md`（**只追加**，不改原有结构与行尾）

### B · `exp/offline-b-framework`
- `FRAMEWORK-PHASE600.md`（298 行；F5 口径收紧、H1/H4 并列、§7 可行性补注）

### C · `exp/offline-c-hal`
- `HAL-INVENTORY.md`、`service-tiers.tsv`、`tier-counts.txt`（**Round 3 更正**：权威口径为 203 unique / 206 declarations / 3 duplicated names；此前写的 204 有误）
- `candidates/tb371fc-min-boot-min-a/`（overlay / backup / manifest / revert.sh）
- `scripts/build-tb371fc-min-boot-vendor.sh`（名单驱动生成）
- `scripts/test-min-boot-candidate.sh`、`scripts/test-min-boot-negative.sh`、`scripts/run-min-boot-selftest.sh`

### D · `exp/offline-d-evidence`
- `host-work/.../los23-local/los23-evidence-collect.py`（重写，1404 行 diff）
- `host-work/.../los23-local/tests/`（`test_evidence_collect.py` 520 行、`check-collector.py`、`make-transcripts.py`、10 个 transcript、`RESULTS.txt`）
- `docs/EVIDENCE/COLLECTOR-CLI.md`（234 行）、`EVIDENCE-GAPS.md`、`TIMEBASE.md`、`LOST-ADB.md`

### 审查报告
- `docs/PORTING/OFFLINE-ROUND1-REVIEW.md`（+Round 2 修订记录与 ttyGS0 基线约束）

> 完整 diff：`git diff 965d0c2..<branch>`；或 GitHub 分支页逐个文件看。

## 3. 离线测试结果

### 3.1 我方复核（Chief 亲自复跑）

| 项 | 命令 | 结果 |
|---|---|---|
| D 采集器单测 | `python -m unittest discover -s tests -p "test_*.py"` | **Ran 18 tests — OK** |
| A NMI 脚本语法 | `bash -n los23-nmi-positive-control.sh` | **exit 0** |
| C min-boot 自测 | `bash scripts/run-min-boot-selftest.sh` | **RESULT: PASS（20 checks, 0 failed）**，含 revert 往返逐文件 sha256 一致 |

### 3.2 各自报告

- **D**：10 个回归场景全部落到 `tests/transcripts/t01..t10`；`RESULTS.txt` 记录静态检查（18 个 argparse 选项、位置参数 `output`、无 tab/尾空格）+ 单测 + 回放。原始 076 回放保留（`los23-evidence-076-pretimeout-replay.json`，sha256 `10411abd…`）。
- **A**：`los23-nmi-positive-control-test.sh` 用假 `/proc`+`/sys` 树 + stub `insmod/dmesg/sleep`，7 个场景 27 条断言全过；`bash -n` 与 `dash -n` 均干净；模块 56/56 符号 CRC 与 6.18.64 `Module.symvers` 一致。
- **C**：统计口径在 Round 3 更正为 **203 unique / 206 declarations / 3 duplicated names**（此前 204 有误）；negative 测试证明 harness 会失败（不是永远 PASS）。
- **B**：纯文档，无脚本。

## 4. D-P1 正确执行命令（已通过参数解析验证）

```powershell
$collector = "<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-d-evidence\host-work\session-helpers\2026-11-28-codex\los23-local\los23-evidence-collect.py"

python $collector `
  "D:\capture\test-079" `
  --adb "D:\TB371FC\platform-tools\adb.exe" `
  --console-port COM7 `
  --usb-interval 0.2 `
  --seconds 600 `
  --post-loss-seconds 60
```

要点：
- 输出目录是**位置参数**，且必须不存在（拒绝覆盖旧证据）
- `--console-port` 可省略：CDC 线程按 `1D6B:0104..0107` 自动发现，掉线重开、COM 号变化跟随
- 结束时输出三个时刻：`log_last_output` / `adb_lost` / `usb_disconnect_detected`，并写入 `timebase.json`

离线验收（不接设备，验证参数与逻辑）：

```powershell
python $collector "$env:TEMP\test-079-dry" --adb "D:\TB371FC\platform-tools\adb.exe" --adb-serial TB371FC-LINUX618-DIAG --console-port COM7 --usb-interval 0.2
```

## 5. A-P1 实际运行时间与安全性

### 5.1 时间

- 单次 IRQ-off 窗口：**实测 12.02 s**（从内核日志 `FINISH in 12020xxxx ns` 取，不再用 15 s 估算）
- 整轮三阶段（T1/T2/T3）墙钟：**约 55–65 s**（含阶段间 20 s 间隔，保证两次 watchdog ping 落在间隔里）
- 相对 30 s 硬件硬超时：12 s 约为其 **40%**；相对检测延迟（`2 × watchdog_thresh = 8 s`）为 **1.5 倍**，留够捕获余量

### 5.2 安全性

1. **只屏蔽本 CPU 中断 12 s**，且每次测试后等待 20 s、确认 `watchdog_ping` 仍在该窗口外正常发生（脚本会数 ping 事件）
2. 不关看门狗、不改 `watchdog_thresh`、不改硬超时
3. 异常退出用 `trap` 恢复 `nmi_watchdog`、`hardlockup_all_cpu_backtrace` 与 trace 事件
4. `-EAGAIN` 是 `test_lockup` 模块的**正常返回**（`lib/test_lockup.c:614`），不再当成加载失败；执行与否由内核日志 `START`/`Finish`/`FINISH` 判定
5. 只接受"硬 LOCKUP 报告"作为通过判据，软锁死单独计数，不混用
6. 必须在 initramfs 阶段跑（watchdogd 接管前），因此**会延长开机**；这一段正是待批的代价

## 6. 仍未解决

1. **34.5 s 盲区到底有没有内容**：D-P1 修好后才谈得上验证；在此之前 H1/H4 只能并列
2. **A-P1 的开机延长**：整轮 55–65 s，是否需要单独排一轮"只跑正对照"的测试
3. **B-P1 的 `ctl.stop zygote` 在 Android 16 是否可用**：已让框诊所核实，结论待回
4. **C-P1 是否值得上机**：HAL 统计已证明"卡住桌面的不是服务太多"；min-a 属于排除性实验
5. **E-P1 的 SELinux 路线**：ACK 默认开 selinux，而当前 Android 16 用户态没有配套策略；是否先做"ACK + 保持 DAC"对照
6. **ttyGS0 已成为基线约束**：下一轮 cmdline 不能去掉它，否则 CDC 通道消失

## 7. 本轮纪律

- 未操作真机
- 未合并任何候选到主研究分支
- 未伪造测试结果；三条关键测试由 Chief 亲自复跑
- A 的 `10-PROGRESS.md` 已改为只追加，不再出现全文重排
