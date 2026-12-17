# test-090 · DPU frame-done 修复上机结果

**结论：补丁已上机并生效于代码，但复位仍然发生（0106 → 失联 63 秒）；`enc33 frame done timeout` 仍在 128.76 s 出现一次，且出现在 USB 已经消失之后。**

---

## 1. 上机配方

| 项 | 值 |
|---|---|
| recovery | `90b3866c161c4958a4e17b789e71e541b71e5647be9536ae249f1cde2536e7b9`（80,601,088 B） |
| 内核 Image | `4cd21935a6c8385b0cb8d9f95a8c41917f752ed6e2c1d7934cac31acb9d9c780`（48,101,384 B） |
| Stage-2 `/init` | `71364982…`（14,817 B）—— `bDeviceClass 0xef / subclass 0x02 / protocol 0x01`，即 **084 复合描述符已合入**，且无 083 的 120 s 交接延时 |
| 配置 | 八核（无 `maxcpus=1`）、无 `audit=0`、**开机动画正常运行** |
| 卡上 vendor | `ea088ba9…`，与内嵌 `image-list` 一致 |
| DAC 修复 | 由 ADB 上线后自动执行（脚本已就绪，但本轮 ADB 未连上，未执行） |

## 2. 时间线

| 时刻 | 事件 |
|---|---|
| 09:47:56.928 | 刷写后引导 |
| 09:48:53.177 | Android kernel USB（0104） |
| 09:50:26.536 | 诊断 USB `0106`（`adbd=running`、`usb_state=adb`、`ffs_ready=1`） |
| 09:51:29.489 | **`0106` 消失（距出现 63.0 秒）** |
| — | 之后重新枚举 R108 stage-1 |

## 3. beacon 首次抓到复位前的完整状态

这是第一次在复位前拿到成体系的设备侧记录（084 的复合描述符让 CDC 在 0106 之后仍可用）：

```
[ 120.769458] pings_ok=[watchdog0@120.769458] fail=[]          ← 120.77 s 有一次真实喂狗
[ 123.31] WDT   watchdog0=active/30/? trace=on
[ 123.31] PROC  zy=749 ss=2096 sf=887 ba=
[ 123.31] USB   udc=configured gadget=a600000.usb ffs=yes adbd=running usb_state=adb ffs_ready=1
[ 123.31] FRAME boot_completed= phase=? zygote=running bootanim=running
[ 123.31] GFX   allocator=found composer=found sf=found drm=card0,renderD128,
[ 127.54] BEACON 最后一拍
[ 128.76] [drm:dpu_encoder_frame_done_timeout:2726] [dpu error]enc33 frame done timeout
```

**关键判读**：

- 123 秒时图形栈是**完整健康**的：allocator / composer / SurfaceFlinger 全部 `found`，DRM `card0` 与 `renderD128` 都在；
- `system_server` pid 2096 在跑，`bootanim=running`，`boot_completed` 仍为空；
- watchdogd 在 **120.77 秒**确实喂过一次狗（`pings_ok` 非空），不是"从未喂狗"；
- **DPU 超时发生在 USB 消失之后**（USB 于 09:51:29 ≈ uptime 127 秒断开，DPU 报错在 128.76 秒）。

## 4. 这条 DPU 超时该怎么定位

时间顺序（先失联、后报 DPU 超时）削弱了「DPU 超时导致复位」的因果方向：更像**复位过程中显示管线停止刷新**造成的次生现象。

按既定要求（不调阈值、不屏蔽日志），下一步应查：

1. `frame_busy_mask` 与 `kickoff` 的置位/清除是否真正同锁：`dpu_encoder_kickoff()` 置位在 `enc_spinlock` 内，而 `dpu_encoder_frame_done_timeout()` 只做 `atomic_xchg`，**未持锁读 `frame_busy_mask`**；
2. 定时器回调与 `atomic_disable` 的 `timer_delete_sync` 之间是否存在「回调已在跑、标志被清零后又被 kickoff 置位」的重入窗口；
3. 若 128.76 秒时 INTF 已经随复位停摆，那么这次超时是**结果**：应改为在 USB 断开时刻之前打一条「最后成功 vblank 时间」记录来判定。

## 5. 仍未解决的观测缺口

- **TF 通道仍 `tf=off`**：beacon 仍不能在 Android 侧写卡（vold FUSE 挂载判不出来），所以 USB 一断就全丢；
- **ADB 仍连不上**：设备侧 `adbd=running`、`ffs_ready=1`、`usb_state=adb` 都正常，但主机 `adb -P 5038 devices` 全程为空 → 主机侧枚举问题，需要单独定位（084 记录的 `usbccgp + MI_00 usbser + MI_02 WinUSB` 分拆是正确方向）；
- 本轮因此没能执行 085 的两项 DAC 修复。

## 6. 证据

`D:\capture\test-090\`：`console-cdc.txt`、`events.jsonl`、`usb-timeline.jsonl`、`adb-090.log`（未触发）
