# 天马彩条、背光与触控现场验收

2026-11-28 北京时间，device01 / spinel / A 槽。以同机验证通过的组合诊断镜像为基线，保留 Linux 6.18.64 Image 与同构建模块。增加天马触控 SPI 节点、同机 `novatek_ts_tm_fw_6.bin`、只读 evdev 采集。设备树只打开既有的天马触控总线与 OEM 板型参数。贴入的固件 SHA-256 为 `9e8642c6c0d2f27a99d64e318b9fefa41c507356008ead7c15bc4aba18c36574`。

## 离线验证与候选

- `tb371fc-m2-touch.img` 为 87,175,168 字节，SHA-256 `c794db0e234a5f87872cc8cb5c96f45bf9060f682a3fd59168b4f4cbb38b8fdf`。R108 boot v2 两次打包一致，容量与两阶段解包通过。
- DTB SHA-256 `c286d87247bad3941d470541bec1ecedae707230715caa14fe43d6df156056c6`。自动核对 GPIO 28–31、PDC、完整 RAM、UFS、USB2、双 DSI、Adreno、PCIe、天马 SPI 节点及触控复位和中断脚。
- Image SHA-256 `95f9f4b96828de103f603ecffe7dc330055f9b6c269d20d1b01bae06770ff219`。同次构建 `nt36523_ts.ko` SHA-256 `159906be568e4e962fbf505375893ed82d0799f106cf1acbd453819fef7574e9`。镜像及原始日志留本机 `outputs/tb371fc-m2-touch/`。

## 真机证据

- 现场确认实体屏可看到彩条。内核模式为 2944×1840@120 Hz，完整帧缓冲彩条哈希与预期相同。两颗 KTZ8866 的寄存器同步响应 511 → 1535 → 128。操作者报告有亮度变化，检测脚本执行过主动切档。
- 触控节点通过 SPI 注册，现场点按和划动产生 96 个 evdev 事件，含 3 次接触和 2 次离开，原始 X 为 9189–9989，原始 Y 为 1469–26970。测试图保持静态。Android 输入、坐标映射及唤醒后的触控仍待验证。
- 同一启动验证八核、完整 RAM、6 个 UFS LUN、CDC、硬件看门狗、Adreno GLES 像素读回及 Wi-Fi 双频扫描 28 个 BSS。取证后返回 A 槽 bootloader Fastboot。
- 第二次启动直接复用镜像，设定亮度 511 后保持 50 秒，时刻 0、25、50 秒的 sysfs 实际亮度均为 511，背光电源状态为 0，显示保持启用。现场确认横屏、摄像头朝上时两半彩条完整，亮度无波动。左上角观察到一个孤立小黑点。全帧哈希匹配预期，仍需原厂系统的纯色图对照定位黑点。取证后恢复亮度并回 Fastboot。[实测摘录](../../evidence/tianma/2026-11-28-visual-touch.txt)

## 复跑

沿用[组合候选入口](29-2026-11-28-INTEGRATED-SMOKE.md)，构建增加 `TB371FC_SOURCE_TOUCH=1`，打包时指定已验的 `TB371FC_TIANMA_TOUCH_FIRMWARE`。在候选旁保留同次 `nt36523_ts.ko` 与原模块清单。给 [CDC 主机工具](../../host-work/session-helpers/2026-11-28-codex/qca-device.py) 增加 `--touch` 检查节点。有现场人员时增加 `--touch-seconds 108`，采集真实点按和滑动。
