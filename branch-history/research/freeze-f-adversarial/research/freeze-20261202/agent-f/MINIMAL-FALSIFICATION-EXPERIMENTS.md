# 最小证伪实验

约束（贯穿全部实验，不得用后续“方便”打破）：

- 不更换 6.18 内核基线（冻结讨论所针对的 ACK 6.18.65 / Android 移植树保持不变）。
- 不修改硬件 watchdog0 的 `timeout=30`（预检已多轮稳定；pretimeout=8 / governor=panic 若要动，必须单独成轮，不得与 panic= 同时变）。
- 不扩大 HAL 排除矩阵，不把 HAL 开关重新当作本轮主变量。
- ramoops / `reboot=w` 不再作为唯一主攻；只作为正控或对照路径。
- 单轮只改变一个预定变量。n 至少 3 次成功失联或 3 次正控，否则不得宣称效应稳定。
- 间隔必须同时公布：last present / first gone / fully absent / first Stage-1，以及 hang（最后成功 snapshot 与最后控制台）到 last present。USB 主时间线采样间隔一并写入。墙钟用 Asia/Shanghai，间隔用主机单调时钟。
- 任何 pstore 结论必须有 **绑定前 raw 转储** 或明确记录“未能转储”；禁止再把失败的 shell 输出写成空目录。
- 止损：无法恢复采集或 90 s 内回不到 Fastboot/Stage-1，使用已有 firststage/recovery 拉回，停止该条件，不改 WDT、不换基线。危险操作（sysrq panic）之间必须回到已知可启动状态。

实验编号 F1–F6。建议执行顺序：F2 与 F3 可准备 Stage-1 变体后先做正控，再做 F1；F4–F6 依附于正控结果。

## F1. panic 超时单变量（必须保留）

**问题：** test-132 的 USB→Stage-1 缩短，是否可单独归因于 `panic=` 从 10 改到 1？

**固定：** 6.18 基线；firststage.img 哈希固定并写入清单；watchdog0 timeout=30、pretimeout=8、governor 不变；`hardlockup_panic` / `softlockup_panic` / `watchdog_thresh` / `nmi_watchdog` / `reboot=` / `log_buf_len` / trace/nohz/csdlock/audit **全部冻结为同一组**。建议冻结为“与 test-133 相同的 clean 家族但去掉 reboot=w 与 log_buf_len=4M”，或冻结为“与 121b 相同的 panic=10 家族”，两族不要在同一对实验里混用。

**唯一变量：** `panic=10` 对 `panic=1`。

**观察：** 自然失联若仍发生，比较 hang→drop 与 drop→Stage-1。预先预测：

- 若 USB 在 `panic()` 开始时就掉，drop→S1 应差约 9 s，hang→drop 应接近 0–数秒（再加检测延迟）。
- 若 USB 在实际复位时才掉，drop→S1 应几乎不随 panic= 变化，hang→drop 才可能差约 9 s。
- test-132（29 s hang→drop，10 s drop→S1）与 test-133（18.5 s hang→drop，18 s drop→S1）目前对不齐上述任一干净预测，所以本实验是必需的，而不是重复 132。

**判定：** 仅当唯一变量下 n≥3 且差稳定、方向符合预先写好的预测，才把“panic= 影响该间隔”升到更强的观察；仍不是硬件根因。若差不稳定或与 132/133 混杂形态相同，则维持“缩短未获单变量支持”。

**止损：** 见文首。不要为了“做出缩短”而改 WDT 或换镜像。

## F2. 已知 panic 正控（分离 H1 / H2 / H3，并挑战 Pseudo-NMI 等同）

**问题：** 在与 F1 相同的固定配置下，一次**确定发生的** `panic()` 会留下什么？自然失联是否像它？

**做法：** 控制台仍活着时执行 `echo c > /proc/sysrq-trigger`（或等价 sysrq）。先用 `panic=0` 或很大的 `panic=` 停在 panic 状态：检查是否出现 `Kernel panic` 文本、`/sys/fs/pstore`、raw `0x9e400000`（若此时已能读）。然后再允许复位（例如再设 panic=1 或手动重启），走完 Stage-1 / 6.18，比较 PON 文案与 F5 的 raw。

可选第二针（仍不改 WDT timeout）：在能证明检测器工作的前提下注入 lockup，看是否出现 hardlockup/NMI 日志并 panic。这是对“Pseudo-NMI 已初始化 ⇒ 自然故障已投递”的直接证伪，不是自然故障的替代。

**判定：**

- 正控有 panic 文本和/或 raw 记录，自然失联没有：支持自然路径接近 H1，或至少不是同一条 pstore 路径。
- 正控停在 panic 时前端/raw 仍空：走向 H2/H3，暂时不要怪 bootloader 清内存。
- 正控与自然失联的 PON 文案若仍完全同型，则 PON 不能用来区分计划 panic 重启与其他 PS_HOLD。

**止损：** 机器停在 panic 超过约定时间无法采集 raw，则记录失败并拉回，不要改基线去“修”panic。

## F3. Stage-1 绑定前 raw 转储（优先分离 H5，并服务 H4/H6）

**问题：** 空的 6.18 前端，是 Stage-1 覆盖/消费造成的吗？内存里到底有没有字节？

**做法：** 准备一枚**明确不注册 ramoops、不启用 ramoops console** 的 Stage-1 变体，或在驱动绑定前把 `0x9e400000` 起 1 MiB hexdump 到可取走的介质/USB。6.18 基线不变。记录该 Stage-1 的 SHA-256（test-132 与 test-133 已经用了两个不同哈希，本实验不得再 silently 换镜像）。

顺序：F2 正控写入可识别字符串 → 复位 → Stage-1 先 dump → 再决定是否 kexec。然后对自然失联重复 dump。

**判定：**

- 正控 raw 有记录，现行会绑定的 Stage-1 之后 6.18 前端为空：H5 成立，且“空列表 = DDR 已清”被直接推翻。
- 正控在绑定前 raw 已空：H5 作为主因被削弱，转向 H1–H4 与刷回问题。
- 自然失联 raw 有无法被 6.18 识别的头：H6。

**止损：** 变体 Stage-1 不能枚举或不能 dump，则停止，保留现行镜像，不改 6.18。

## F4. 读回与格式（H6，含修复 133b 类失败）

**问题：** 我们是否在用错误的读法宣布“空”？

**做法：** 修复 adb/PowerShell 引号；同一窗口同时保留 raw hexdump、`ls -la /sys/fs/pstore`、`mount`、dmesg 扫描结果。任何内核挂载 pstore 之前先 raw。用 F2 的已知字符串检查 4.19 与 6.18 是否识别对方的头（deflate、ecc=0）。禁止把 stderr 当目录列表。核对 `TB371FC_PSTORE_BEGIN/END` 诊断是否真的会列出全部记录类型（对照脚本/内核侧实现，只读）。

**判定：** 若 raw 非空而 `ls` 为空，H6 成立。若脚本再次失败，实验记失败，不记“空 ramoops”。

**止损：** 读失败不重试到改动内核；只修主机脚本。

## F5. 缓存刷回与 bootloader（H3 / H4，次优先）

仅当 F2 显示 “panic 文本存在但复位后 raw 为空”，或 F3 显示“绑定前 raw 已空但正控时前端曾非空”时才升级为主实验。

**做法：** 在 panic=0 停机状态下读 raw，执行明确的 cache maintenance 后再读；对比计划 `reboot` / `reboot=w` / sysrq panic 重启 / 自然失联（WDT timeout 始终为 30）。若有 bootloader 打印或早期入口 dump，放到 Stage-1 更前面。

**判定：** 刷回前后 raw 从空变非空，支持 H3。计划重启能保留、Hard Reset 入口后魔数消失且 dump 足够早，才把 H4 升为有证据的假说——仍不要把 PMIC 'cold' boot 文案单独当成证明。

**止损：** 没有足够早的 dump 时，H4 保持开放，不得标“已排除”或“已证实”。

## F6. 明确拒绝两种错误等同

**普通 kexec ≠ crash kexec。** 观察项必须分开记录：计划路径的 `kexec_loaded=1` 与 6.18 起来，不得填写为 “crash kexec 通过”。若将来要测 crash kexec，需在崩溃前证明 crash kernel 已加载，并证明自然故障/sysrq 时切到的是它而不是 PBL→Stage-1。本轮不把该测试列为必须，以免扩大范围；只要求不再根据 133 的计划 kexec 下结论。

**Pseudo-NMI 初始化 ≠ 已投递。** 自然失联窗口必须出现 NMI/hardlockup/panic 日志才可声称投递。F2 的 lockup 针是能力验证，不能代替自然窗口里的日志。

## 明确不做的事

- 不把下一轮做成“再 warm reset 一次看 ramoops 是否还空”的单点主攻。
- 不并行打开新的 HAL 组合。
- 不降低或提高硬件 WDT timeout 来“配合”panic=。
- 不更换 6.18 基线去修 pstore。
- 不在读回脚本仍会破引号时宣布空/非空。
