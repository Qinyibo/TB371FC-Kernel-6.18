# 总证伪审计（Agent F）

- 工作时间：2026-12-02，未另标时均为 **Asia/Shanghai (UTC+8)**
- 冻结基线：`review/offline-round1` @ `4cd07760643fa2b2f81080e48fafc86558267db7`
- 方法：只读离线；时间点、间隔、cmdline、USB 事件均回溯到 `D:\capture` 原始文件。不把其他 Agent 的摘要当作已核证据。不编造根因。离线不宣称 E4/E5。
- 详细专章：`TEST-133-EMPTY-RAMOOPS-HYPOTHESES.md`（当前最高优先级）、`TEST-132-TIMELINE-AND-ALTERNATIVES.md`、`MINIMAL-FALSIFICATION-EXPERIMENTS.md`、`TOP5-REQUERY.md`

## 0. 当前最高优先级

**test-133 的 PMIC 'cold' boot 文案加上空 ramoops/pstore 前端，不能直接证明 DDR 被清空。**

这是本轮审计的主结论（观察层可站住，因果层不能站住）。六种仍开放的机制、各自的证据/反证/最小实验见 `TEST-133-EMPTY-RAMOOPS-HYPOTHESES.md`，此处只给审计判断：

| 声称 | 判断 | 等级 | 主要缺口 |
| --- | --- | --- | --- |
| test-133 / 133b 在 6.18 启动诊断里 pstore 前端没有列出记录 | 能站住（观察） | E3 | 诊断块是否穷尽所有记录类型，尚未对照源码逐行核实 |
| test-133 `pre185` 的 `/sys/fs/pstore` 为 `total 0` | 能站住（观察），但该时刻在本轮自然失联**之前** | E3 | 不能用来解释本轮失联之后的内存内容 |
| test-133b `pstore-adb.txt` 证明 pstore 为空 | **站不住** | 无效材料 | 文件是 `no closing quote` 的脚本失败，不是目录列表 |
| 失联后 Stage-1 打印 Hard Reset + 'cold' boot + PS_HOLD | 能站住（观察） | E3 | 计划性 Fastboot→Stage-1 也是同一组文案 |
| 上述观察证明 DDR 被清空 | **站不住** | 不超过 E0/E1 | 未做绑定前 raw 转储；H1–H6 均未分离 |
| 普通 kexec 成功（`kexec_loaded=1`）等于 crash kexec 成功 | **站不住** | E0 若被等同 | 自然失联后第一身份是 Stage-1，不是 crash kernel |
| Pseudo-NMI 已初始化等于自然故障时已投递/已 panic | **站不住** | E0 若被等同 | 只有启动期 “Pseudo-NMIs enabled”，失联窗口无 NMI/hardlockup/panic 行 |

当前相对更值得先证伪的方向不是“再做一个 warm reset”，而是：**(1) Stage-1 绑定前的 raw 转储（H5/H6）**；**(2) sysrq 正控分离是否发生过 panic（H1/H2/H3）**。ramoops/warm reset 可以保留为对照路径之一，不再当作唯一主攻。

## 1. 证据等级（本文件一律遵守）

- **E0** 无出处、或把文案/初始化误当成因果。
- **E1** 二手摘要或仅有通用机制类比。
- **E2** 有原始日志，但单轮、多变量混杂、关键窗口缺测，或观察与结论之间还有未排除的替代机制。
- **E3** 由原始日志独立重建、定义清楚、可交叉核对，仍是离线观测，没有单变量干预。
- **E4/E5** 本审计不使用。

## 2. 能站住的声称

1. **test-132 的 USB 断开到 Stage-1 再枚举，按与对照轮相同的定义，确实短于 panic=10 对照簇。** 独立测量（`usb-timeline.jsonl`，主机单调时钟）：last present → first Stage-1 = 10.297 s，误差窗约 9.875–10.297 s（以接口首次变空为掉落上界）或 9.453–10.297 s（以完全无 COM 为掉落上界）。声称值 9.77 s 落在“完全 absent / 辅助监视器”附近，但不是本审计对主时间线（约 200 ms 采样）的点估计。等级：**E3（间隔本身）**。
2. **panic=10 对照轮（至少 test-120、121b、123、124、127、128、130、131）在同一套定义下形成稳定簇：last present → Stage-1 为 17.969–18.234 s。** 声称的 16.9–17.3 s 与本测量同数量级，但数值偏低，可能来自不同端点或更粗的 `usb-monitor`（test-132 上监视器约 9.75 s）。等级：**E3（簇的存在与范围）**；把历史声称 16.9–17.3 s 当成精确点估计则只到 E2。
3. **test-132 一次改了远不止两个参数。** 相对已取出 cmdline 的 panic=10 轮（121b/123/124/128），test-132 把 `panic=10` 改为 `panic=1`，并增加 `hardlockup_panic=1`、`softlockup_panic=1`、`audit=0`，同时**删掉** `nohz=off`、`csdlock_debug=1`、一整组 `trace_event=` 与 `trace_buf_size=32K`。实验名称中的 “clean-cmdline” 本身就是混杂源。等级：**E3**。
4. **test-133 在同样的 panic=1 + lockup_panic=1 下，USB→Stage-1 回到 18.078 s，落入对照簇。** 本轮还多了 `reboot=w`、`log_buf_len=4M`，且 firststage.img SHA-256 与 test-132 不同。等级：**E3（间隔）**；它足以削弱“panic=1 必然把该间隔缩到约 10 s”，尚不足以单独解释 test-132 为什么短。
5. **自然失联不是“USB 一掉，内核才刚死”。** 对照轮与 test-132 都出现“ADB/控制台先停、USB 小工具还在约 27–30 s”（test-133 约 16.5–18.5 s）然后才掉枚举。等级：**E3（现象）**。
6. **硬件 watchdog0 在多轮 pre185 中为 timeout=30、pretimeout=8、governor=panic、bootstatus=0；wdt_bark 计数在预检时为 0。** 这只说明预检时刻，不能排除失联后咬狗。等级：**E3（预检值）**。
7. **第 0 节关于空 ramoops / cold boot / 失败读回 / 错误等同的观察层判断。**

## 3. 站不住的声称

1. **“间隔缩短是因为把 panic 改成 1（或因为 hardlockup_panic=1）”——尚未被单变量证明，当前站不住为因果结论。** 一次改多个 cmdline 项；test-133 同为 panic=1 却是 18.08 s；test-132 的缩短量约 7.7–8.0 s，也不是 9 s 的干净差值。最高 **E2（值得保留的假说）**，不是已证实。
2. **“空 pstore + cold boot ⇒ DDR 被清空”。** 站不住。见专章。
3. **“没有 Kernel panic 行 ⇒ 一定没有 panic”。** 站不住到“已排除”。控制台在 USB 掉落前 16–28 s 已停写。最高 E2 作为 H1 的线索。
4. **“Pseudo-NMI / nmi_watchdog / hardlockup_panic 已在自然故障中发挥作用”。** 只有启动初始化，失联窗口无投递证据。站不住。
5. **“计划路径 kexec_loaded=1 证明崩溃转储路径可用”。** 站不住。
6. **把 test-133b 的 pstore-adb.txt 当作空目录。** 站不住。
7. **把 Stage-1 控制台里每隔约 5 s 重复一次的同一组 PON 日志当成多次独立冷启动。** 站不住。

## 4. 实验质量问题（含 test-132 与 test-133）

1. **多变量**：test-132 不是“只改 panic 与 hardlockup_panic”。test-133 又引入 `reboot=w`、`log_buf_len=4M` 和新的 firststage.img。单变量因果尚未开始。
2. **对照定义漂移**：历史 16.9–17.3 s 与本审计 17.97–18.23 s（last present→Stage-1）不一致，必须在以后的实验里写死端点（建议同时公布 last present / first gone / fully absent / first Stage-1 与采样间隔）。
3. **采样误差已量化但仍被点估计掩盖**：主时间线 p50≈203 ms，不是可以写出 9.77 这种两位小数而不给窗口的测量。
4. **关键窗口缺测**：panic/复位当下没有客体日志；CDC 先于 USB 死亡；test-132 失联后回到 Fastboot，**没有**失联后的 6.18 pstore 诊断；test-133 的 `postLossSeconds=20` 短于 Stage-1→6.18 的完整窗口，读回落到 133b。
5. **读回脚本不合格**：133b 用户态 pstore 命令因引号错误失败，却留下了可能被误读的产物文件。
6. **Stage-1 可能污染观察**：讨论空 ramoops 时，6.18 的检查发生在 Stage-1 已运行约 70 s 之后；两轮 firststage.img 哈希不同。
7. **本审计按指示不扩大 HAL 排除、不更换 6.18 内核基线、不改硬件 WDT 超时。** 这些不是因为那些问题已解决，而是实验带宽应留给 panic 单变量与 pstore 链条的最小证伪。

## 5. 对“已排除”假说与补丁回归的复核（有限范围）

本轮未把 HAL 排除矩阵重新做一遍（按转向指示）。就与复位/pstore 相关、且本轮日志能直接咬合的条目：

- **“预检时 wdt_bark=0 / bootstatus=0 ⇒ 本轮不是 watchdog 复位”**：不能排除。预检在 uptime≈115 s，失联在 ≈190–200 s。预检之后完全可能咬狗。保持“未排除”。
- **“无 panic 打印 ⇒ 已排除软件 panic 复位”**：不能排除，见第 3 节。保持开放（H1 仍只是假说）。
- **“Pseudo-NMI 已启用 ⇒ 自然 hardlockup 路径已验证”**：回归意义下应视为**未验证**，不是已通过。
- **计划 kexec 补丁（冻结树 `patches/recovery/0001-r108-arm64-separate-kexec-reset-helper.patch`）**：文件名即把 kexec 与 reset 分开。计划路径手递成功不能当作该补丁在崩溃路径上的回归通过。
- 显示 / HAL / zygote 相关的历史排除，本轮没有新的独立证伪，也没有新的独立证实。不在此扩大。

## 6. 替代假设清单（解释 test-132 间隔变短，但不必然是 panic= 生效）

完整计算见时间轴文档。摘要：

- A. USB 掉落点相对“真正复位”前移或后移（定义/小工具残存差异），使测到的 USB→Stage-1 变短，复位总时间未按 panic 差值变化。
- B. Stage-1 / firststage.img 或固件路径不同，启动到枚举变快（test-132 与 133 镜像哈希不同，132 的 10.3 s 未在 133 再现）。
- C. 主机枚举或 COM 重开差异（test-132 控制台在 Stage-1 出现后约 3.4 s 才恢复；间隔定义若滑到控制台恢复会变形）。
- D. 采样端点与辅助监视器（750 ms 级）造成约 1 s 量级的表观差。
- E. 其他 cmdline 清理（关掉 trace/nohz/csdlock）改变了挂死或复位形态。
- F. 复位源本身不同（硬件 WDT vs panic reboot vs 别的 PS_HOLD），boot 用时不同。
- G. 单轮偶然（n=1）。test-133 已提供一个反例，指向 G/B/F 比“panic=1 的稳定效应”更优先。

## 7. 最小证伪方向（不改基线、不改 WDT 超时、不扩 HAL）

只保留并强调：

1. **panic 超时单变量**：在冻结的 6.18 基线上，cmdline 其余项固定，只改 `panic=1` 与 `panic=10`（lockup_panic 等要么两边都关、要么两边都开，但不得再与 clean-cmdline 同时变），硬件 watchdog0 保持 timeout=30。n≥3。使用第 2 节的间隔定义，并同时报 hang→drop 与 drop→Stage-1。
2. **空 ramoops 六种可能的最小分离**，优先 H5 raw 转储与 sysrq 正控，见专章与实验文档。

## 8. 材料缺口与阻碍

- 没有 Stage-1 绑定 ramoops 之前的 `0x9e400000` raw 转储。
- 没有自然失联或 sysrq panic 当下的客体日志。
- test-133b 用户态读回失败。
- 冻结树不包含 test-132/133 的正式实验记录（冻结提交说明只覆盖到 test-119..131）；本审计以 `D:\capture` 原始日志为准。
- 未在用户电脑 clone 仓库；未操作真机；未推送。
