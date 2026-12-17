# 86 · Goodix、SMB1396 与 CTN730 运行时收敛

## 基线与实机观察

2026-12-08 23:23–23:30（北京时间），`device-01`，TB371FC，A 槽，ACK 6.18.65 #15，原生 UFS。源码基线为协作分支 `f6250a3351ea74e1076bc7c5cfc565387aadac85`。已部署 boot/super 的身份沿用[报告 82](82-2026-12-08-VENUS-DMAHEAP-PERSISTENCE.md)。本轮未重启、刷写或解绑设备。

- Goodix、SMB1396 PPS、CTN730 原模块均在运行。Goodix 模块有两个引用。CTN730 为 `present=1`、`online=0`，与当前无充电验收的基线一致。
- 连接电脑时，TCPM 报告 `online=1`，USB 类型是 `C`，`smb1396-cp/online=0`。临时 tracefs 实例只采集总线 16、地址 0x34 的 `i2c_read` 与 `smbus_read`，10.03 秒内记录 50 次读，无溢出。采样结束后删除实例。现有 SMB1396 状态函数每轮最多读五个寄存器，与该轮约五次每秒一致。

```text
TCPM online=1
TCPM usb_type=[C] PD PD_PPS PD_SPR_AVS PD_PPS_SPR_AVS
smb1396-cp online=0
uptime 6463.19..6473.22
entries-in-buffer/entries-written: 50/50
i2c_read: i2c-16 #1 a=034 f=0001 l=1
```

## 改动与验证范围

| 驱动 | 改动与边界 | 验证 |
| --- | --- | --- |
| [Goodix](../../tools/biometrics/goodix-fp/tb371fc_goodix_fp.c) | 文件持有自己的设备引用，解绑后旧 FD 返回 `ENODEV`。停止并同步在途 IRQ 后释放 Netlink socket。接收回调从内核接收 socket 取设备，并用 RCU 保证解绑时的对象存活。合并同样返回成功的 HAL 兼容命令，保留协议号、IOCTL 和正常 IRQ 处理。 | 宿主验证旧 FD、同 magic 兼容命令、回调和释放顺序。尚未验证实机指纹录入、模板、解锁及解绑重绑。 |
| [SMB1396](../../tools/bringup-20261207/fastcharge-smb1396/tb371fc_smb1396_pps.c) | 空闲且为非 PD/PPS 电源时，在读电量计、USB ADC 和五个电荷泵寄存器前返回。保留每秒 TCPM 探测、PPS 启动与 500 ms 活动巡检、停止确认和回退。删去四个未被消费的遥测字段。 | 宿主覆盖 Type-C、PD、PPS、属性读取错误、重新插拔、正在充电和丢合同。50 次为原驱动实测。改版后的事务数、拔线待机能耗以及实际充电行为待实机对照。 |
| [CTN730](../../tools/bringup-20261207/stylus-ctn730/tb371fc_ctn730.c) | 删除仅用于缓存固定控制器在位状态的私有分配。要求 I²C 精确读取一个字节，短读返回 `EIO`，电源接口注册失败时由 probe 返回原错误。成功路径继续公开原有三个属性。 | 宿主覆盖短读、总线错误、注册失败和成功。磁吸笔实际充电仍未验收。 |

[宿主 ASan/UBSan 测试](../../scripts/los23/host/test-tb371fc-peripheral-drivers.py)抽取本次修改的源码路径，用桩模拟设备操作。Goodix 的调用关系核对了锁住 `misc_open`/deregister 的 ACK 源码，以及 Netlink 内核接收时的 skb 所有权。测试未覆盖内核并发和硬件时序。目前已有云主机关闭 SSH 连接，本轮未编成新模块、未刷入。运行时改动净减七行。[ACK misc](https://raw.githubusercontent.com/aosp-mirror/kernel_common/c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/char/misc.c) · [ACK Netlink](https://raw.githubusercontent.com/aosp-mirror/kernel_common/c22205f6c5bc5c483d45ffd8d39340a505976a2a/net/netlink/af_netlink.c)

## PPS VBUS 读回与启动等待边界

23:42 后继续审核控制环。旧的 STARTING 路径在 ADC 读取失败或读为零时越过了等待条件，仍可能开启开关。若电压持续过低，也可能重复发送同一上限请求且没有退出上限。修复后，开泵要求有效的 VBUS 采样满足现有电压窗口。六轮仍未就绪走现有的关泵、固定 PD 回退及冷却。仅在能读取电源电压上限且增加请求成功时更新请求值。在 ACTIVE 状态，连续两轮 VBUS 无效或低于 6 V 走同一停泵路径。正常电压窗口、固定 PD 回退和现有充电目标沿用历史验证。

本轮实机只读了当前 USB-C 供电 ADC `4905872` µV，`smb1396-cp/online=0`。未连接独立 PPS 充电器，也未部署补丁。宿主新增测试覆盖零电压、能力读取失败、请求失败和确认、到达上限后的有界等待、有效启泵，以及运行中一过性和连续丢失电压读数。使用报告 74 的同型号充电器和相同保护配置做下一次真机验收。[既有 PPS 真机记录](74-2026-12-07-PPS-STOP-READBACK.md)
