# test-160 · 给整机挂起对照准备独立 RTC 闹钟

2026-12-02，离线构建和回读通过。159 Wi-Fi 候选与本候选分别以 156 为底。

## 157 断联能确认到哪一步

- 内核最后两条记录是 237.919651 秒的 `PM: suspend entry (s2idle)` 与 237.924327 秒的文件系统同步。USB 此后消失。没有记录到挂起完成、唤醒、panic 或复位。
- 156 的 DWC3 设备树已有 `wakeup-source`，但 `dr_mode` 是 peripheral。当前 `dwc3-qcom.c` 只在 host 角色且允许唤醒时启用 wrapper 上的 PHY 唤醒中断。ADB/CDC 在线不构成整机的独立唤醒源。
- 当前 `qcom-wdt.c` 会在系统休眠后段停掉正在使用的看门狗，恢复时重新启动。没有回 Fastboot 无法证明挂起完成，也无法断定硬件卡死。
- 156 开机日志确认 ramoops 注册在 `0x9e400000`，应在下一次可达时先读取可见的 `console-ramoops-*` 和 `dmesg-ramoops-*`。157 本身没有回读。当前 `CONFIG_PM_DEBUG` 关闭，现有 Image 无法直接使用 `pm_test` 或 `pm_print_times`。

## 单变量候选

`/var/tmp/tb371fc-overnight-20261128/captured-b/r108-runtime.dtb` 的 SHA-256 为 `28d75a33434590abad69ec9a5cf3d627492ade0d07c079f9cc8b230440db26d3`。在 PMIC 0 下读取到 `qcom,pm8150_rtc`，compatible 为 `qcom,pm8941-rtc`，IRQ 为 `<0 0x61 1 0>`。按同一 ACK 树的 `pm8150.dtsi` 和 `qcom-pm8xxx-rtc.yaml` 补上 `rtc@6000`、计时寄存器 `0x6000` 和闹钟寄存器 `0x6100`。驱动会注册 RTC IRQ 为设备唤醒中断。

156 到 160 的二阶段 DTB 只新增此节点。未添加 `allow-set-time`。原始 Image、initramfs 和 cmdline 逐字节一致，保留 `mem=4608M` 及原 Fastboot 回退路径。离线验证覆盖 RAM、TLMM、PDC、UFS/USB、天马双 DSI、Adreno、触控。原有 PON 电源键子节点仍待另外接入和验证。

同次 ACK 构建的 `rtc-pm8xxx.ko` 单独随镜像留本机，31 个符号 CRC 通过，未设开机自动加载。候选 boot v2 大小为 81,289,216 B，位于 `D:/capture/test-160-ack-rtc-alarm-img/`。

2026-12-03 复核同次构建的 `.config` 为 `CONFIG_RTC_DRV_PM8XXX=m`。校验 160 二阶段四项 SHA-256 后列出 initramfs 文件，确认归档内没有该模块。清单在 `D:/capture/test-163-ack-nbd-cdc/test-160-cpio.txt`。160 当前待验收的是模块加载后的清醒闹钟 IRQ 和后续独立唤醒。

| 文件 | SHA-256 |
| --- | --- |
| `tb371fc-android16-firststage.img` | `f57274729ffc3f6d4bb5d64c407729daa29ca9e0018c47e02140661e02944049` |
| `rtc-pm8xxx.ko` | `698b59a86c1e41f6b39013ba3ca1374b6047abca5476dab224ef723b360bcdf3` |

复现使用 `tools/ack-workflow/tb371fc-pm8150-rtc.dtsi` 和原 156 DTB。DTC 将原 DTB 反编译成 DTS 后附加片段，再重新生成 DTB。替换二阶段 `board.dtb`，更新 `SHA256SUMS`，沿用 R108 的 `--source-handoff` 打包入口。构建与解包位于 `/var/tmp/tb371fc-ack-wake.1Whe8r`。

## 实机顺序

1. USB 恢复后先保存上一轮证据，按 [158 计划](TEST-157-ACK-SCREEN-CYCLE.md) 用原 156 验证只关屏、不触发整机挂起。保留正常桌面和认证 ADB。
2. 160 只写已核对的 `<DEVICE-SERIAL>/spinel/A` 的 `recovery_a`。认证 ADB 可用后，将校验过的 `rtc-pm8xxx.ko` 放到挂载在 RAM loop2 的 `/data/local/tmp/` 并手动加载。由 `tb371fc-rtc-irq-check.sh` 选择真实 PM8150 RTC，检查未占用闹钟和唤醒状态，写入一次相对闹钟并在清醒状态观察 IRQ 计数。同步采集 /dev/kmsg 和 USB，检查警告及系统时钟是否随 RTC bind 跳变。
3. 清醒闹钟 IRQ 通过后，才做一次显式定时唤醒对照。先读回已设置的正数闹钟，再进入 s2idle，采集唤醒 IRQ、`PM: suspend exit`、USB 重枚举和同一 boot ID。单独记录显示恢复及触控固件结果。清醒时闹钟能打断 CPU，还需证明它能把整机从 s2idle 叫醒。

## 166 · 164 基线的 RTC 自动加载候选

复用 164 的第一阶段内核及 DTB、第二阶段 ACK Image 和 cmdline、只读 TF 载荷和 3300 秒回退时限。二阶段 DTB 规范化差异只有同机证据支持的 `rtc@6000`。把通过 31 项 CRC、vermagic 和 SHA-256 核验的 160 同次模块加到 initramfs，Android 交接前加载。加载失败时将 `insmod` 错误写入日志，Android 继续启动。构建工具是 `tools/ack-workflow/add-rtc-to-initramfs.py`。

boot v2 与二阶段四项回读均通过。镜像 83,939,328 字节，路径 `D:/capture/test-166-ack-rtc-early/tb371fc-android16-firststage.img`，SHA-256 `6000e7ea7eedc7e7266dc6aabcd09f5207fd03331648a0c6f8acb2331b35bc43`。WSL 工作目录为 `/var/tmp/tb371fc-ack-rtc-early.1mnB4S`。镜像待上机，清醒时 IRQ 优先于 s2idle 唤醒。

## 171 · 170 基线的 RTC 对照

从 170 最终镜像提取二阶段载荷并验证哈希。沿用同一 Image、cmdline、Wi-Fi vendor、电量计、R108 140 秒和二阶段 900 秒回退。DTB 只新增 `/soc@0/spmi@c440000/pmic@0/rtc@6000`，未启用 `allow-set-time`。initramfs 只新增已通过 31 项 CRC 的 `rtc-pm8xxx.ko` 和 Android 交接前的加载语句。首阶段 kernel、DTB、DTBO 和回退 helper 回读均与 170 相同。

boot v2 回读及二阶段四项哈希通过。镜像 84,234,240 字节，路径 `D:/capture/test-171-ack-wifi-gauge-rtc/tb371fc-android16-firststage.img`，SHA-256 `5ff9916d6258235e912671483725f86859fed976ccaedcd1b2b789541b7cac96`。该目录有 `build.sh`、DTB 与 initramfs 差异、模块 CRC 核验及主机预检脚本。

### 171 真机

首次仅刷 `recovery_a`。第二阶段已枚举 ACM/NCM 的 PID 0105，主机未打开 COM5、NCM 未连通且未传 vendor。08:42:22 回到同机 Fastboot。由于该轮缺少第二阶段串口日志，触发返回的具体原因未证实。

第二次从同一 recovery 启动，未新增写入。COM5 正常打开，vendor 全量校验通过，123.973 秒装入 RTC 模块。142.42 秒取得同一启动的认证 ADB，确认 `rtc0` 来源为 PM8150 的 `rtc@6000`，唤醒已启用，闹钟 IRQ 217。内核将系统墙钟设为 PMIC 原始计数对应的 1970-02-02，该计数可独立用来测试相对闹钟，墙钟校准仍需另行处理。[实机摘录](../../evidence/los23/local-test-171-ack-wifi-gauge-rtc-live/rtc-qualification.txt)

238.72 秒 Android 开机完成。清醒时探测约 18 秒后返回失败，随后通过同一启动的 ADB 确认仍为 Awake，IRQ 217 所有在线核计数为 0。补充比较器采集通过 `wakealarm` 设定相对 10 秒的闹钟，读回 RTC 秒数 2815816 和 `alarm_IRQ=yes`。最后一笔 RTC 样本为 2815810。Android 随即因默认 60 秒超时开始息屏，298.425 秒记录面板关闭通知，随后 USB 断开。显式休眠对照没有通过清醒闹钟闸门，未发送休眠请求。

08:58:19 短暂恢复认证 ADB，回读内核记录显示 298.950 秒进入 s2idle、837.837 秒由 IRQ 181 PCIe PME 触发唤醒、838.862 秒退出 s2idle。触控固件恢复返回 `-EPERM`。841.69 秒仍是同一启动 ID，框架仍完成启动。随后 USB 再次断开，09:00:57 采集结束时未看到 Fastboot。此次唤醒发生在 PCIe PME 记录之后，RTC 比较器和 IRQ 的完整到期区间仍未取到。

下一次冷启动先把 RAM 数据盘的 `screen_off_timeout` 调到 1200000 并回读。记录比较时刻前后的 RTC 秒数、闹钟启用位、IRQ 217 和 PMIC 父中断。如果清醒时的同一次样本已明确跨过比较时刻而 IRQ 仍不动，下一步是取得同机 R108 的清醒闹钟对照，分别核对比较器和 SPMI 父中断。整机休眠仅在清醒闹钟中断通过后测试。
