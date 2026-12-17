# 离线研发轮次报告 · Round 1（2026-11-30）

执行端：DS Bot 离线研发组（Chief 统筹）
基线：`origin/exp/linux618-source-rebuild` @ `965d0c2`
性质：**全部离线**。本轮没有任何真机操作（无 ADB / Fastboot / 串口 / 刷写 / 重启 / 改属性）。

---

## 1. GitHub 状态

### 1.1 主研究分支

| 项 | 值 |
|---|---|
| 分支 | `exp/linux618-source-rebuild` |
| HEAD | `965d0c2 Preserve the 076 init and prepare runtime NMI verification` |

### 1.2 本轮候选分支

| 分支 | HEAD | 内容 |
|---|---|---|
| `exp/offline-a-nmi` | `29bb88f` | 复位时间线重建、六假说证据表、pseudo-NMI 正对照脚本与 `test_lockup.ko` |
| `exp/offline-b-framework` | `8db2665` | Phase 600 → 复位的 Framework 行为与主动重启路径排查 |
| `exp/offline-c-hal` | `4c707f8` | HAL 全量清单（446 行）+ 最小启动 vendor 候选 min-a（6 个外围服务，含备份与回退） |
| `exp/offline-d-evidence` | `a2cab68` | 独立采集器（862 行）+ 证据缺口清单 + 时间基准 + 失联取证方案 |
| `exp/offline-e-ack` | `7daa839` | ACK 6.18 迁移差异与风险清单 + 25 个板级补丁的 patchcheck 证据 |

### 1.3 新增文件

```
NMI-RESET-ANALYSIS.md
FRAMEWORK-PHASE600.md
HAL-INVENTORY.md
MIN-BOOT-VENDOR.md
candidates/tb371fc-min-boot-min-a/{README.md,SHA256SUMS,overlay/,backup/,revert.sh}
docs/EVIDENCE/{EVIDENCE-GAPS.md,LOST-ADB.md,TIMEBASE.md}
host-work/session-helpers/2026-11-28-codex/los23-local/los23-evidence-collect.py
host-work/session-helpers/2026-11-28-codex/los23-local/los23-nmi-positive-control.sh
ACK-MIGRATION-DIFF.md
evidence/ack/2026-11-30-*.{tsv,csv}
```

---

## 2. 调查结论

### 2.1 已确认事实

**F1｜253.7 s 之后的 34.5 s 盲区，已确认是主机侧的采集缺口；设备在这段时间是否仍有输出，尚未验证。**
- 设备 cmdline 同时有 `console=ttyMSM0` 与 `console=ttyGS0`；`/proc/consoles` 在 uptime 230.53 s 仍把 `ttyGS0` 列为 `EC p`（启用）
- 但主机 `stage2-cdc.log` 到 `[82.078]` 就停了（这是**主机不再读取**，不等于设备不再输出）
- 来源：`NMI-RESET-ANALYSIS.md` §2、`evidence/los23/local-test-076-watchdog-pretimeout/` 原始 `stage2-cdc.log` 与设备侧 `/proc/consoles` 回读

**F2｜`sysctl.kernel.panic_on_rcu_stall=1` 在 6.18.64 上是无效参数。**
- 该树没有通用的 `sysctl.*` cmdline 解析器，initramfs 也没有写这个 sysctl
- 所以"RCU stall 就 panic"这张网**从未布上**
- 来源：`NMI-RESET-ANALYSIS.md` §2(b)；内核树 `lib/` 与 cmdline 解析路径核对

**F3｜`250.659 s` 只是"被观测到的"最后一次喂狗。**
- 下一次 ping 应在 6.5 s 后（257 s 左右），而 ADB 在 253.7 s 已死——观测中断早于下一次 ping
- 来源：`NMI-RESET-ANALYSIS.md` §0/§2；watchdog trace 间隔 10 s

**F4｜pretimeout/bark 没有日志是配置使然，不能当作"bark 没发生"。**
- `watchdog_notify_pretimeout()` 在 `wdd->gov == NULL` 时直接返回，不产生任何日志
- 来源：`NMI-RESET-ANALYSIS.md` §2；`drivers/watchdog/watchdog_pretimeout.c`

**F5｜Phase 600 完成后 0.2–1.1 s 是日志停止时间；两轮独立启动都撞在同一相位边界，但这不是 USB 物理断开/复位时刻。**
- 日志里没有任何 Framework 主动重启特征（无 reboot / Watchdog / RescueParty）
- 来源：`FRAMEWORK-PHASE600.md` §0/§1

**F6｜ACK 6.18.65 上，TB371FC 的 25 个板级补丁逐条结果与 stable 6.18.64 相同，没有一处 ACK 特有套用失败。**
- 差异集中在：内核配置（Android 专用接口）、KMI/模块 ABI、memfd-ashmem 补丁
- 来源：`ACK-MIGRATION-DIFF.md`；`evidence/ack/2026-11-30-patchcheck/*.csv`

### 2.2 已排除（或降到最低优先级）的假说

| 假说 | 状态 | 依据 |
|---|---|---|
| Framework 主动 reboot | **降到最低** | F5：无任何重启特征日志 |
| 指纹重试导致的连锁 | 已排除（上一轮） | test-076 指纹易失对照 |
| 控制台日志级别导致 | 已排除（上一轮） | 级别 4 也照样复位 |
| "253.7 s 后设备不再输出" | 已排除 | F1：是主机不读 |
| "没看到 bark 就是没 bark" | 已排除该推理 | F4 |

### 2.3 尚未确认

- **H1 看门狗 bite** 与 **H4 内核 panic（panic=10）**：两者都能解释 288.22 s 的硬复位和 PMIC 的 Hard Reset/PS_HOLD 记录，目前无法区分
- **RCU stall / hardlockup** 是否真的发生：`panic_on_rcu_stall` 从未生效，且没有 NMI 观测证据
- 253.7–288.22 s 之间设备到底在做什么（约 34.5 s）

### 2.4 当前最可能的技术障碍

**不是"某项功能没配好"，而是"复位窗口根本没有被观测到"。**
在补上这 34.5 s 的观测之前，任何关于复位源的结论都是推断。

---

## 3. 离线研发成果

### 3.1 A · 内核复位

| 项 | 内容 |
|---|---|
| 分析 | `NMI-RESET-ANALYSIS.md`（379 行）：首次把主机时钟与内核 uptime 对齐（t0 = 06:24:09.726Z，两锚点互差 4 ms）；六假说证据表；真机验证方案 |
| 新脚本 | `los23-nmi-positive-control.sh`（152 行）：T1/T2/T3 三段，用 `test_lockup` 制造**受控 IRQ-masked hardlockup**，验证 pseudo-NMI 能不能真的报警（而不是只会计数） |
| 构建改动 | `los23-build-memfd-nmi.sh`：`--enable` 列表加 `TEST_LOCKUP`（命令级变量覆盖，不动 Image 与既有 `.config`） |
| 编出产物 | `lib/test_lockup.ko`（16:29 编出，vermagic 校验通过；哈希见 `NMI-RESET-ANALYSIS.md` §5-P1） |
| 基线核对 | test-078 的 `Image` `1f6416f9…`（48,232,456 B）、`.config` `f29e1778…`、`Module.symvers` `6528567b…`、三个模块哈希，全部与提交说明一致 |

### 3.2 B · Framework

| 项 | 内容 |
|---|---|
| 分析 | `FRAMEWORK-PHASE600.md`（298 行）：Phase 600→1000 调用链（AOSP 16 源码行号）、250 s 前后 Framework 在做什么、主动重启路径逐条 |
| 判据 | §7 给出**零镜像改动**的二分方案：在 Phase 550 / Phase 600 到点时 `setprop ctl.stop zygote`，看设备是否仍复位 |

### 3.3 C · HAL 与最小启动

| 项 | 内容 |
|---|---|
| 清单 | `HAL-INVENTORY.md`（446 行）：全部厂商 HAL / init rc / VINTF，按 T0–T4 分级 |
| 结论 | 桌面必需 = T0 13 个 + T1 19 个 = **32 个**；其余 172 个第一轮只动 **6 个**外围服务 |
| 候选 | `candidates/tb371fc-min-boot-min-a/`：overlay + backup + `replaced-files.tsv` + `revert.sh`，全部可逆；**未刷写、未执行** |

### 3.4 D · 诊断工具

| 项 | 内容 |
|---|---|
| 采集器 | `los23-evidence-collect.py`（862 行）：四路独立采集（USB 亚秒 / CDC 控制台 / ADB 流 / 快照锚点），ADB 卡死不影响其他三路；设备消失后继续采并记录重新枚举；结束时给出 `timebase.json` 与未记录窗口长度 |
| 文档 | `EVIDENCE-GAPS.md`、`LOST-ADB.md`、`TIMEBASE.md` |
| 回放 | `los23-evidence-076-pretimeout-replay.json`：用真实 076 时序回放算法，主机侧验证不依赖真机 |

### 3.5 E · ACK 迁移

| 项 | 内容 |
|---|---|
| 基线 | `kernel/common` `android17-6.18-lts` `c22205f6…`（6.18.65） |
| 结论 | 25 个板级补丁逐条相同、无 ACK 特有失败；差异在配置/KMI/memfd-ashmem |
| 风险 | **SELinux**（stable 侧 DAC、ACK 默认开 selinux）与 **Rust 工具链** |
| 证据 | `evidence/ack/2026-11-30-config-symbols.tsv`、`.../patchcheck/*.csv` |

---

## 4. 待审查方案

### 4.1 A-P1 · pseudo-NMI 正对照（推荐先审）

- **改什么**：`los23-build-memfd-nmi.sh` 的 `--enable` 列表加 `TEST_LOCKUP`；新增 `los23-nmi-positive-control.sh`
- **依据**：`arch/arm64/kernel/watchdog_hld.c` 在 pseudo-NMI 关闭时仍能初始化成功，导致"能计数但永远看不到屏蔽中断的 CPU"；只有正对照能证明"能报警"
- **风险**：低。`TEST_LOCKUP` 只在 initramfs 阶段手动 insmod，且 12 s irq-off 远低于 30 s 硬件 bite
- **与 test-078 的区别**：test-078 是"编入 + 读计数器"；P1 是"制造受控硬锁死 + 反向对照"
- **可上机状态**：脚本与模块已就绪；**需要真机执行**

### 4.2 B-P1 · zygote 停止二分

- **改什么**：不改镜像；只在运行时 `setprop ctl.stop zygote`
- **依据**：F5 的相位边界
- **风险**：中。停 zygote 会重启框架，属于改变设备运行状态
- **判据**：停掉后活过 180 s → Framework 侧；仍在原 uptime±2 s 内复位 → 底层
- **可上机状态**：命令已写好，**需批准**

### 4.3 C-P1 · min-boot 候选 min-a

- **改什么**：6 个外围服务的 rc（overlay），backup 保存原件
- **依据**：`HAL-INVENTORY.md` 的分级
- **风险**：中。删服务会改变启动行为；但全部可逆（`revert.sh` + 重新刷 vendor raw）
- **区别**：不是"大扫除"，只动 6 个无桌面职责、无自有 VINTF 声明的服务
- **可上机状态**：候选已生成，**未打包、未刷写**

### 4.4 D-P1 · 采集器

- **改什么**：新增一个采集脚本，不改现有工具
- **依据**：F1（主机不读 CDC）直接导致 34.5 s 盲区
- **风险**：低。只读主机状态与已授权的只读 ADB/COM 通道
- **可上机状态**：静态检查 + 回放通过，**可直接用**

### 4.5 E-P1 · ACK 迁移

- **改什么**：本轮无代码改动，只有差异与风险清单
- **风险**：SELinux 打开后的用户态策略与 Rust 工具链
- **可上机状态**：**不具备**（本轮定位为差异审计，不是可刷候选）

---

## 5. 真机执行准备（按优先级）

### 5.1 第一优先：补上 34.5 s 盲区（D-P1）

```bash
python3 los23-evidence-collect.py \
  --adb <adb.exe> --serial <DEVICE-SERIAL> \
  --cdc-com COM<n> --usb-poll-ms 300 \
  --duration-sec 600 --post-loss-seconds 60 \
  --out D:\capture\test-079
```

验收：
- `timebase.json` 里 `unlogged_window_s` < 1 s（现在约 34.5 s）
- `usb.jsonl` 有消失与重新枚举两条记录
- `cdc.log` 覆盖到复位时刻

### 5.2 第二优先：pseudo-NMI 正对照（A-P1，initramfs 阶段）

```bash
sh los23-nmi-positive-control.sh /lib/modules/$(uname -r)/test_lockup.ko
```

判据：
- T2 必须产生 hardlockup 报告 → 证明 pseudo-NMI 能送达
- T3（反向对照，关 NMI）不应产生报告 → 证明报告来自 NMI 而不是别的路径
- 退出码 0 = 三段全跑；3 = T2 无报告（pseudo-NMI 未建立）

### 5.3 第三优先：zygote 二分（B-P1，需批准）

见 `FRAMEWORK-PHASE600.md` §7。

### 5.4 回退

- 内核类：重新刷回 `test-076` 的 recovery（`local-test-076-memfd-ashmem/tb371fc-android16-firststage.img`，sha256 `fe63433f…`）
- vendor 类：重刷 `vendor-graphics-v1.raw` 或 `vendor-074.raw`
- 运行状态类（zygote）：重启设备即恢复

---

## 6. 需要 ChatGPT 决策的问题

1. **先补观测还是先做二分？** 我倾向先用 D-P1 补上 34.5 s 盲区——因为 H1/H4 的区分完全依赖这段时间，而 B-P1 的 zygote 二分是在"已知会复位"的前提下做归因。
2. **A-P1 的 insmod 窗口**：正对照必须在 initramfs 阶段（watchdogd 接管前），这会延长开机时间约 15 s，是否接受？
3. **C-P1 是否值得做**：HAL 统计已证明"卡住桌面的不是服务太多"（F5），min-a 候选更多是排除性实验；如果优先级低于观测，可以先不动。
4. **E-P1 的 SELinux 风险**：ACK 默认开 selinux，而当前 Android 16 用户态没有配套策略。是否要在迁移线先做"ACK 但保持 DAC"的对照？
5. **34.5 s 的观测方案**：D-P1 依赖 CDC 控制台（`console=ttyGS0`）。如果下一轮改 cmdline 去掉 ttyGS0，这条通道就没了——是否要把"保留 ttyGS0"写进基线约束？

---

## 7. 本轮的方法学说明

- 所有结论都带"证据/行号"；标"待确认"的即本轮拿不到的数据
- 没有把"编译成功"当"验证通过"：A-P1 明确要求正对照 + 反向对照
- 没有把"没观测到"当"没发生"：F4 就是这条的教训
- 五个分支互不干扰，均未合并进主研究基线

---

## 8. Round 2 修订记录（2026-11-30，按 ChatGPT 审查意见）

ChatGPT 已完成第一轮审查，下列事实被要求收紧口径，本文件已改：

1. **ttyGS0 在 230.53 s 启用 ≠ 253.7 s 之后持续有输出**。已确认的只是"主机采集缺口"；设备是否仍持续输出，**尚未验证**（需要下一轮 CDC 实测）。
2. **Phase 600 后 0.2–1.1 s 是"日志停止时间"**，不是 USB 物理复位时刻。两者之间可能还隔了数十秒（见 F1 的 34.5 s）。
3. **H1（看门狗 bite）与 H4（内核 panic）仍然并列待证**，本报告不给出偏向结论。
4. **250.659 s 只是最后一次被观测到的喂狗**。

审查决定（本轮执行中）：
- D-P1：原则批准、优先级最高，但**采集器修订前禁止上机**
- A-P1：暂缓，修复脚本并重新验证
- B-P1：保留，不执行
- C-P1：保留离线候选，补齐统计与自测
- E-P1：继续独立研究，不迁移主线
- **ttyGS0：正式保留为当前诊断基线约束**

本轮仍全程离线，无任何真机操作。