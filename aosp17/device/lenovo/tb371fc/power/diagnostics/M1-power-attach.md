# M1 电源实测，2026-12-12

本次只热载 Type-C 模块，沿用本次开机的 MM8013 通知和电源标签。指纹服务隔离仍生效。
驱动原始 Build ID 为 d9dce7e2d3d4e2832d50b944e4179ce037036974，测试版为 899f996d24c7290a2c945f3f6be0a3db0a6e5818。
寄存器 0x1550 从 0x06 变成 0x07。对应 [linux-usb 提案 1/4](https://lore-kernel.gnuweeb.org/linux-usb/sashiko-outbox-263102%40kernel.org/T/)。
重载后临时恢复 TCPM 的 8 个 sysfs_batteryinfo 标签。未验证冷启动或持久化。

M1-power-attach.csv 使用设备 uptime 秒，电池单位为 µV、µA、µAh、0.1°C。负电流对应净充入。hard 是 sig-tx IRQ 累计值，须与同名 log 的 TCPM 记录合读。online 来自 PM8150B 观察节点。tcpm_uv 和 tcpm_max 是 TCPM 通告，不能作为实测输入功率。空 extra 表示相关可选属性未导出。

- 电脑 USB 起始重试两次后进入 SNK_READY。10598.17 至 11213.25 秒的 124 点均充电，2322 到 2376 mAh，26% 到 27%。Android 晚一个采样点跟随。
- 拔线后换 USB-A 墙充。新一轮初始重试两次后再次进入 SNK_READY。11288.33 至 11608.33 秒的 65 点中，VBUS、CC、sig-tx 计数保持不变，净电流均为充电方向，平均约 280 mA，2380 到 2407 mAh。状态有 4 点 Discharging，healthd 也有短暂 st=3，不能判为全程 Charging。
- 两端都没有 PD 合同。墙充读数 0x1307=0x21、0x1308=0x10、0x1370=0x0a、0x1108=0x0a。6.18 qcom_smbx.c 和高通 smb5-reg.h 均将 bit 4 定义为 FLOAT，不能按旧板级源码中的 DCP 解释。ICL 与 AICL 均为 500 mA。未改变限流和温控。
- 仅 USB-A 适配器经过这次外接测试。此前会循环的 USB-C 3A 接入场景尚未复现验证，PD、PPS、泵启动与最大输入功率待测。
