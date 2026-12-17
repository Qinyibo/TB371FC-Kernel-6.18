# test-089 · 运行时停 min-a 六服务对照（2026-12-01 09:00）

**结论：仍然复位，窗口未改变（0106 → 消失 63.0 秒）。停掉 min-a 六个非核心服务不是复位原因。**

## 做法

不重新打包。直接刷 test-087 recovery `b6fd843349673953cef5c8f6becc45aa95c3fe5d78039f51ada5c489d606f7d5`，
沿用同一 TF 载荷（vendor `ea088ba9…`、audit=0、八核、DAC 权限修复、停用启动动画），
Android 起来后经认证 ADB 在**本次启动内**集中停止六个服务。

## 时间线

| 时刻 | 事件 |
|---|---|
| 08:56:22.802 | 刷 `recovery_a` 后引导 |
| 09:00:50.112 | 诊断 USB `0106` 出现（uptime ≈212 s） |
| 09:00:51.165 | ADB 首见，立即执行 `setprop ctl.stop` |
| 09:00:51.579–09:00:52.294 | 六个服务全部 `→ stopped` |
| 09:01:20.102 | 最后一次成功 ADB 采样（uptime 241.99） |
| 09:01:53.128 | USB `0106` 消失（**距 0106 出现 63.0 秒**） |
| 09:02:11.128 | 重新枚举 R108 stage-1 |

## 六个服务的实际状态迁移

```
wfdhdcphalservice      running    → stopped
wfdvndservice          running    → stopped
wifidisplayhalservice  running    → stopped
sxrd                   restarting → stopped
qvrd_vndr              restarting → stopped
display-color-hal-1-0  restarting → stopped
```

## 观测项

| 观测 | 结果 |
|---|---|
| `UPDATABLE_CRASHING` | **仍出现**：uptime 230.24 起 `sys.init.updatable_crashing=1`（来源是其他服务） |
| `sys.powerctl` / reboot / shutdown 记录 | **全程为空**，没有软件主动重启命令 |
| 是否越过约 73 秒窗口 | **没有**，63.0 秒即失联 |
| 是否进入桌面 | 没有，`sys.boot_completed` 始终为空 |
| zygote / surfaceflinger | 全程 `running`，直到失联 |
| 下次启动的 PMIC 记录 | `Power-off reason: Triggered from PS_HOLD (PS_HOLD/MSM Controlled Shutdown)` |

## 判读

- 停掉 min-a 六服务后，`sxrd` / `qvrd_vndr` / `display-color-hal-1-0` 三个原本 `restarting` 的确实被钉住，
  但 `updatable_crashing` 仍被其他服务置 1，说明还有别的原厂服务在反复退出。
- 失联窗口与 087/088 的 72.6/72.9 秒、以及更早的 62.7 秒同属一个区间，**没有因停服务而改变**。
- `PMIC PS_HOLD` 是下次启动里的历史记录，只能说明上一次是 MSM 控制关断，**不能单独区分看门狗与软件复位**。

## 下一步（按既定路线）

不再逐个停服务。转向：
1. 内核复位机制（watchdog 实例、真实喂狗事件、bootstatus）；
2. DPU / Framework 的实际故障修复（084 两轮都在失联前出现同一个 DPU 编码器超时）。

## 证据

`D:\capture\test-089\`：`adb-089.log`（含停止动作与逐 5 秒采样）、`events.jsonl`、`usb-timeline.jsonl`、`console-cdc.txt`
