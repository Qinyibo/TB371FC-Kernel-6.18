# 最值得重查的 5 个问题

排序原则：先堵住会把整条因果链带偏的误读，再做能一举分离多种假说的测量。不更换 6.18 基线，不改硬件 WDT 超时，不扩大 HAL 排除。详细实验见 `MINIMAL-FALSIFICATION-EXPERIMENTS.md` 与 `TEST-133-EMPTY-RAMOOPS-HYPOTHESES.md`。

## 1. 空 ramoops + 'cold' boot 是否被误读成“DDR 已清空”？

这是当前最高优先级。test-133 / 133b 确实在 6.18 的 `TB371FC_PSTORE_*` 块里没有列出记录，失联后 Stage-1 也打印 Hard Reset + 'cold' boot / PS_HOLD；但同一组 PON 文案出现在计划性启动里，133b 的 `pstore-adb.txt` 还是引号错误而不是目录列表。六种机制（panic 未执行、写失败、缓存未落盘、bootloader 清理、Stage-1 覆盖、读回/格式不匹配）都还开放。

**重查动作：** Stage-1 绑定前对 `0x9e400000` 做 raw 转储（F3），同时修复读回（F4），并用 sysrq 正控（F2）看“已知写入”能否在同一复位文案下存活。

## 2. test-132 的间隔缩短，在单变量下能否再现？

独立测量：test-132 last present→Stage-1 为 10.297 s（窗口约 9.88–10.30 s），panic=10 对照簇为 17.969–18.234 s，缩短是真的。但 test-132 一次改了 panic、lockup_panic 并清理 trace/nohz/csdlock；test-133 同样 panic=1 却回到 18.078 s，还换了 firststage.img、加了 `reboot=w`。hang→drop 在 132 仍约 29 s，并不像 panic=1 在挂死后 1 s 复位。

**重查动作：** F1（只改 `panic=1`/`10`，镜像与 WDT 与其余 cmdline 全冻住，n≥3），同时报 hang→drop 与 drop→S1。在此之前不要把 9.77 s 写成已证实的 panic 效应。

## 3. 自然失联路径上究竟有没有执行过 panic / NMI？

两轮控制台 `Kernel panic` 计数为 0，kmsg 在 I/O 死亡前也没有 lockup/NMI。但这发生在 CDC 已停、USB 还要再活 16–29 s 的窗口里，不能直接排除迟到的 panic 或完全沉默的硬件复位。Pseudo-NMI 与 `hardlockup_panic=1` 目前只有启动期初始化证据。

**重查动作：** F2 正控建立“有 panic 时日志和 pstore 长什么样”的底板，再回到自然窗口对照。没有底板之前，不要把“无打印”写成已排除，也不要把“已 enabled”写成已投递。

## 4. Stage-1（4.19 recovery-kexec）是否在污染 pstore 观察，以及两份不同哈希的 firststage.img 是否改变了 USB→Stage-1 时间？

6.18 的空前端检查发生在 Stage-1 已运行约 70 s 之后。计划路径上 `kexec_loaded=1` 只能证明日常手递，不能证明 crash kexec。test-132 与 test-133 的 firststage.img 大小相同、SHA-256 不同，而两轮的 drop→S1 分别是 10.3 s 与 18.1 s，镜像是必须钉死的混杂。

**重查动作：** 与 F3 合并：固定并公布 Stage-1 哈希；做不绑定 ramoops 的 dump 变体；禁止在比较间隔时悄悄换镜像。普通 kexec 成功不得再写进“崩溃转储已验证”。

## 5. 硬件 watchdog（timeout=30 / pretimeout=8 / governor=panic）与 USB 掉落时刻的关系，是否被 panic= 叙事掩盖？

多数 panic=10 轮以及 test-132 的 hang→drop 在 27–30 s 附近，与 timeout=30 或“最后一次 pet 后再等一个周期”相容，但最后一次被记录的 pet 与真正最后一次 pet 之间有缺口（test-132 kmsg 停在 199.9 s，最后记录 pet 在 191.0 s）。test-133 的 hang→drop 却是 18.5 s，对不齐同一套 30 s。预检时 `wdt_bark=0` / `bootstatus=0` 不能排除之后咬狗。

**重查动作：** 在 F1 中保持 WDT 超时不变，把 hang→drop 当作一等观察而不是附录；补上失联前 WDT pet 的连续记录（不要只靠 4 s 一次的 DIAG 行）。不要用调节 timeout 去迁就 panic= 假说。若要动 pretimeout 或 governor，单独成轮。

---

若只能做两件事：先做 **问题 1 的 raw 转储 + 修复读回**，再做 **问题 2 的 panic 单变量**。这两件都能在不换内核基线、不改硬件 WDT 超时、不扩 HAL 的前提下完成。
