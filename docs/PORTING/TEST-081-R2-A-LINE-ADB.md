# test-081 R2 · A 线结论：ADB 不是主机问题，设备从未暴露 ADB 接口

时间：2026-12-01 00:05–00:16
设备：<DEVICE-SERIAL>，目前停在 fastboot，未再引导。

**一句话：PID 0106 这个节点是 CDC-ACM（Class 02/02/01），不是 ADB（Class FF/42/01）。adbd 从头到尾没有把 adb 功能挂到 gadget 上，所以主机侧无论是哪个 adb 都看不到设备。**

---

## 1. 决定性证据

设备在 0106 状态时，Windows 实际读到的兼容 ID：

```
DEVPKEY_Device_HardwareIds   = USB\VID_1D6B&PID_0106&REV_0618
DEVPKEY_Device_CompatibleIds = USB\MS_COMP_WINUSB
                               USB\COMPAT_VID_1D6B&Class_02&SubClass_02&Prot_01
                               USB\Class_02&SubClass_02&Prot_01      ← CDC-ACM
DEVPKEY_Device_Service       = WINUSB
Status                       = OK
```

ADB 接口的判据是 `Class_FF&SubClass_42&Prot_01`。现场没有这个节点，
也没有 `PID_0106&MI_0x` 子接口，只有一个整设备节点 → **gadget 里只有诊断 CDC，没有 adb 功能**。

同一时刻 `adb -P 5038 devices` 为空，而设备状态是 `OK`，
所以不是「驱动没装」「端口被占」这一类主机问题。

## 2. 顺带查出的真实主机问题（已修，但不是本次根因）

| 问题 | 证据 | 处理 |
|---|---|---|
| 5037 被 Oppo Connect 的 adb **36.0.1** 占用 | `pid=16236 path=C:\Program Files\Oppo Connect\daemon\bin\adb.exe`，22:21:21 启动 | 停止该进程 |
| SDK adb 37.0.3 每次都在跟那个外来 server 说话 | `adb devices` 实际由 36.0.1 应答 | 把 SDK server 独立放到 **5038**（pid 27032，路径已核对） |
| `adb_usb.ini` 缺我们的 VID | 原内容只有 0x2D95/0x9BB5/0x18D1/0x0E8D | 已备份并追加 `0x1D6B` |

修完之后用相同的 R2 镜像做了一次针对性复验（run5），0106 依然从枚举到消失，
adb 依然看不到 —— 这就把「主机侧问题」这一支**排除**了。

## 3. run5 的精确时间线（第三次独立引导）

| 时刻 | 事件 |
|---|---|
| 00:10:23.690 | `fastboot reboot recovery`（我主动） |
| 00:10:43.696 | R108 stage1（PID 0104） |
| 00:11:00.837 | `handshake_sent` |
| 00:11:21.040 | android_usb **PID 0104** 出现（Android 内核起来） |
| 00:12:52.602 | PID 0104 **消失**（正常的 USB 重配置，不是复位） |
| 00:12:53.821 | android_usb **PID 0106** 出现 |
| 00:13:56.540 | PID 0106 消失（**62.7 s**） |
| 00:14:06.056 | R108 stage1 重新枚举（9.5 s 后） |
| ~00:15:10 | stage1 等不到触发串，回 bootloader |
| 00:15:52 | fastboot |

## 4. 必须修正的一个数：73 秒并不是恒定值

| 轮次 | 0106 → 消失 | 0104 → R108 | handshake → R108 |
|---|---|---|---|
| run1 | **72.844 s** | 172.4 s | 193.0 s |
| run2 | **72.656 s** | 183.6 s | 204.2 s |
| **run5** | **62.711 s** | 165.0 s | 185.2 s |

run1 与 run2 确实只差 0.188 s，但 **run5 少了 10 秒**。
所以「固定 73 秒超时」这个说法目前只在两轮成立，第三轮不成立；
B 线不能用一个尚未复现的恒定值当根因，需要先解释这 10 秒差异
（可能来自 0104→0106 的时机差：run1 是 88.7 s，run5 是 92.8 s）。

## 5. 结论与去向

1. **A 线（ADB 恢复）在主机侧已无剩余动作**：主机干净，server 独立，驱动正常；设备不提供 adb 功能。
2. 想要 ADB，必须让设备侧的 adbd 真正把 adb function 加进 gadget（`sys.usb.config`、FunctionFS、adbd 启动）——这是 C 线要解决的事，不是重新构建 recovery 能修的。
3. 在拿到 ADB 之前，只有 CDC 诊断通道可用，所以 C 线（不依赖 ADB 的诊断能力）优先级实际上升了。
4. 已按指令停止重复引导；设备停在 fastboot。

## 6. 证据

- run5 原始：`D:\capture\test-081-run5\`（events.jsonl、usb-timeline.jsonl、console-cdc.txt）
- 属性读取记录见本文第 1 节，命令为 `Get-PnpDeviceProperty -KeyName DEVPKEY_Device_CompatibleIds`

---

## 7. 追加（2026-12-01 00:29）：adbd 其实起来了

回查三轮 R2 的控制台，**adbd 每轮都启动了**：

```
init: processing action (sys.usb.config=adb && sys.usb.configfs=0) from (/system/etc/init/hw/init.usb.rc:41)
init: starting service 'adbd'...
init: Created socket '/dev/socket/adbd', mode 660, user 1000, group 1000
init: ... started service 'adbd' has pid 861 / 864 / 869   (run1 / run2 / run5)
```

而且 `/system/etc/init/init.tb371fc-test-adb.rc` 在三轮里都被解析并执行了
（`processing action (ro.boot.tb371fc_usb_adb=1 && init)`），
076/079/080 里也是同样两行 —— **这条规则没有丢失**。

所以故障点收窄为：

1. adbd 进程启动了；
2. 但 USB 上暴露的仍只有 CDC-ACM（0106，class 02/02/01），没有 FF/42/01；
3. 走的是 `sys.usb.configfs=0` 的**老式 android_usb 路径**，不是 configfs 复合。

需要区分两种可能：

- (a) 老式 gadget 里 adb function 没被绑上（与 console CDC 抢同一 UDC）；
- (b) 复合设备里 adb 接口其实存在，只是 Windows 没有单独枚举出子节点。

**判据**：下一轮在 0106 窗口直接抓**完整 USB configuration/interface 描述符**。
工具已就绪：`D:\capture\usb-descriptors.py`（pyusb 1.3.1 + libusb-package 后端），
只读描述符、不 claim 接口、不发任何数据。已用 fastboot 设备验证可用：

```
== device 18d1:d00d  class=0x00/0x00/0x00
   interface 0.0: class=0xff subclass=0x42 protocol=0x03   ← fastboot 的标准形态
```

如果下一轮 0106 上只能读到一条 class 02/02/01、没有 FF/42/01，
就是 (a)，要在 `/system/etc/init/init.tb371fc-test-adb.rc` 或对应 overlay 里修 UDC 竞争，
而不是重打 recovery。
