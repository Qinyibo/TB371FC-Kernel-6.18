# 246–247 · 普通启动的 gzip 对照与 ACK 实体键节点

2026-12-04 21:11–21:14，北京时间。两轮在 <DEVICE-SERIAL> / spinel / 解锁 A 槽完成。

## 246 普通 boot_a 的 gzip 阳性对照

| 项目 | 244 的 216 控制 | 246 |
| --- | --- | --- |
| 内核 | 原厂 4.19.325 raw Image | 同一 Image 的 gzip |
| 同一份 ramdisk | 28,987,228 字节 | 字节完全一致 |
| 同一组三个 DTB | 1,609,491 字节 | 字节完全一致 |
| 认证 ADB 与专属引导标记 | 24.422 秒 | 25.172 秒 |
| 最终运行时 DTB SHA-256 | d3c4cb61193ffa8b0ed4cd7e592a6071b9ffbfddf027cbaf0f73dc0d796909fa | 相同 |

重算 boot v2 内核长度和旧式 ID，保留其余头字段、压缩后的 ramdisk、三个 DTB 及分区末尾的零填充。解压内核逐字节等同于 216。test-246.img 为 100,663,296 字节，SHA-256 为 7aaa43cb972aa85509ff53ad46f38bb9c569b6d3cad87b4921cca24604af271a。同机普通启动路径确认能从 boot_a 解压并执行一个 gzip 内核，且没有改变此控制的最终设备树。237 的失败仍需定位到实际载荷的装载、DTB 处理、内核入口或 USB 之前的驱动阶段。

本轮只写 boot_a。通过独立原 TWRP 回读候选整分区，再恢复原镜像并整区核对。原始脚本、包、ETW、运行时设备树和取证在 D:/capture/test-246-stock-kernel-gzip-control/。usb-246.etl SHA-256 为 66c675ccba974b8537b0fefecbf673ea401be8ef474800fa6c32748f9aaf90b4。

## 247 单独接入实体按键板级节点

协作分支 e154e9b 已在 device01 的 kexec 路线上现场按过三个键。247 将同一板级键映射接入 245，保留当前直启 ACK 的 SPMI 父中断配置，未导入协作分支的清理 APID 驱动补丁。DTB 语义差异局限于 PM8150 上的 PON 两个子节点、GPIO6 与根 GPIO 键。ARM64 Image、ramdisk 和 cmdline 均通过回读对比保持原样。DeepSeek 只读作业 2952c49bf2415968b788560aa73e275f 完成。源码复核确认协作补丁的 APID 清理在 bus_init 无条件执行，直启路径需要独立验收。

| 产物 | 字节规格 | SHA-256 |
| --- | --- | --- |
| test-247.img | 26,849,280 | d448f2578fb279bc4528e4356943eb3f2b105a0970cfbfb457be063569b36341 |
| keys.dtb | DTB | 0e9f767553e3805990a4e72f8ec4e8da42ab5a5dddf73f94ddc72b7aded9c9d5 |

只写 recovery_a 并由其直接启动 ACK。使用机内 UFS system/vendor 和 RAM 数据卷，认证 ADB 在内核 48.94 秒读到 sys.boot_completed=1。evdev 已声明 KEY_POWER、KEY_VOLUMEDOWN 和 KEY_VOLUMEUP，三个 IRQ 分别为 128、129、183。无人现场按键，此窗口三路计数均为 0。实按后的事件、唤醒和配合 60/120 Hz 的回归仍待补验。

两轮均自动回同机 Fastboot。最终原 TWRP ADB 读到 A 槽和电量 63%，boot_a 整区 SHA-256 为 123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626，recovery_a 整区为 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7。247 原始镜像、源码、运行时 FDT、ETW、CDC 和 ADB 记录在 D:/capture/test-247-direct-keys-probe/。keys-state.txt SHA-256 为 91bbdfae9df88b55d29c53872c359e88c95a8b2fc536dfa4d7d809c6e90b0432。
