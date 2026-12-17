# test-079 执行方案（等待 ChatGPT 批准）

目标：用**已验证的 076 故障基线**跑一轮完整启动，只在主机侧加强观测，回答「253.7 s 之后到底发生了什么」。
**不改内核、DTB、vendor、initramfs、启动参数。**

---

## 0. 本轮唯一变量

| 项 | 076 基线（不变） | 本轮改动 |
|---|---|---|
| 内核 / DTB / initramfs | 不变 | — |
| vendor / odm | 不变 | — |
| 启动参数 | 不变（**含 `console=ttyGS0`**） | — |
| 主机观测 | 旧采集器 | **D-P1 采集器 + `--handshake`** |

---

## 1. 基线核对（上机前必做）

```powershell
# 1) 设备身份
D:\TB371FC\platform-tools\fastboot.exe devices
# 期望：<DEVICE-SERIAL>  fastboot

D:\TB371FC\platform-tools\fastboot.exe -s <DEVICE-SERIAL> getvar current-slot   # a
D:\TB371FC\platform-tools\fastboot.exe -s <DEVICE-SERIAL> getvar unlocked        # yes
D:\TB371FC\platform-tools\fastboot.exe -s <DEVICE-SERIAL> getvar partition-size:recovery_a  # 0x6400000

# 2) 镜像哈希（必须与 076 记录一致）
$img = "<HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\outputs\tb371fc-linux618-android16\local-test-076-memfd-ashmem\tb371fc-android16-firststage.img"
(Get-FileHash $img -Algorithm SHA256).Hash.ToLower()
# 期望：fe63433fa7a3e487d84e1967afe5416dd015a02df3527205c3be76cd3aec78b2
# 大小：80,596,992 B
```

哈希不符 → **停止**，不刷。

---

## 2. 单一控制者与 R108 握手

**只允许一个进程碰串口**：采集器 `--handshake` 模式自己完成握手。

- 采集器打开 stage1 CDC（`1D6B:0104`，COM 自动发现）
- 看到 `online CPUs: 0` **且** `6.18 handoff ready: waiting for one host trigger` → 写一次 `TB371FC-LINUX618\n`
- 写完后**不关端口**，继续读 stage2，避免日志断档
- 60 s 没等到标记 → 记 `handshake_timeout`，不写触发串

> 不允许另外起一个脚本去写同一个 COM 口（Windows 串口独占，会造成握手失败）。

---

## 3. 执行顺序

```powershell
# 3.1 刷 recovery_a（只刷这一个分区）
D:\TB371FC\platform-tools\fastboot.exe -s <DEVICE-SERIAL> flash recovery_a $img

# 3.2 起采集（先起采集，再重启进 recovery）
python $collector `
  "D:\capture\test-079" `
  --adb "D:\TB371FC\platform-tools\adb.exe" `
  --adb-port 5038 `
  --adb-serial TB371FC-LINUX618-DIAG `
  --handshake `
  --usb-interval 0.2 `
  --seconds 900 `
  --post-loss-seconds 120

# 3.3 另一个窗口：重启进 recovery（采集器已在等）
D:\TB371FC\platform-tools\fastboot.exe -s <DEVICE-SERIAL> reboot recovery
```

**关键顺序**：采集器先起（它会等 CDC 出现），再 reboot。不要反过来。

---

## 4. 采集覆盖范围

| 通道 | 频率 | 覆盖 |
|---|---|---|
| USB 枚举（独立线程） | 200 ms | 从 fastboot → R108 stage1 → DIAG → 消失 → 重新枚举 |
| CDC 控制台（stage1 + stage2） | 连续 | 从握手前一直到复位 |
| ADB（5038 / `TB371FC-LINUX618-DIAG`） | 按间隔 | uptime、boot_id、服务状态、watchdog 状态 |
| 快照锚点 | 每次快照 | `/proc/uptime`、boot_id、RTC、watchdog state/timeout/pretimeout |

ADB 卡死不影响 CDC 与 USB（三路独立）。

---

## 5. 判据（本轮要回答的三个问题）

1. **34.495 s 的未记录窗口是否被消除**
   - `timebase.json` 的 `unlogged_window_s` **< 1 s** → 观测补上了
2. **253.7 s 之后设备是否仍在输出**
   - CDC 日志在 253.7 s 之后仍有内容 → 设备没死，是旧采集器没读
   - CDC 日志在 253.7 s 前后同时停止 → 设备确实停了
3. **复位时刻与 USB 断开时刻**
   - `log_last_output` / `adb_lost` / `usb_disconnect_detected` 三个时刻分别记录
   - 若 `usb_disconnect_detected` 明显晚于 `log_last_output`（约 34 s），说明中间设备仍活着

---

## 6. 采集链路自检（不单独做短测）

按加速指令：**在正式实验启动过程中检查采集链路**。

启动后 60 s 内检查：
- `usb.jsonl` 至少 2 条变化（fastboot → stage1/DIAG）
- `cdc.log` 有内容且持续增长
- `events.jsonl` 出现 `handshake_sent`

任一不满足 → **立即停止**，排查采集链路，不继续跑无效实验。

---

## 7. 停止条件

| 条件 | 动作 |
|---|---|
| 采集链路自检失败（60 s 内无 USB 变化 / 无 CDC / 无 handshake_sent） | 立即停止，保现场，不重跑 |
| 设备在 900 s 内未回到 Fastboot 且无 USB 事件 | 停止，报告（可能卡死） |
| 串口被占用 / 握手超时 | 停止，报告，不重复发触发串 |
| 出现任何需要改内核/vendor 才能继续的情况 | 停止，回报 |

**不把 USB 断联直接当崩溃，不把 PS_HOLD 直接当看门狗复位。**

---

## 8. 回退

- 镜像级：重刷上一版 recovery（`/var/tmp/tb371fc-overnight-20261128/recovery-backup.img`，100 MB，OEM 备份）
- 数据级：本轮不写 UFS 任何分区，`recovery_a` 是唯一写入点
- 实验本身：设备自动回 Fastboot（076 基线既有行为）

---

## 9. 本轮明确不做

- 不跑 A-P1（pseudo-NMI 正对照）
- 不跑 B-P1（zygote 冻结）
- 不刷 C-P1（min-a vendor）
- 不改 cmdline（`console=ttyGS0` 保留）
- 不切 test-077 / 不迁移 ACK

---

## 10. 交付物（实验后）

- `timebase.json`（三个时刻 + unlogged_window）
- `usb.jsonl`、`cdc.log`、`adb.log`、`snapshots.jsonl`
- 一句话结论：34.495 s 窗口是否被消除、253.7 s 之后设备是否仍输出
- 若发生复位：PMIC PON/PS_HOLD 原文 + pstore/ramoops（若可读）
