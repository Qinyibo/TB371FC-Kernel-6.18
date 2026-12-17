# 58 - TB371FC 144Hz 模式候选构建与面板命令待核对项

- **日期**：2026-12-05（北京时间）
- **协作分支**：`collab/ack618-usb-bugfix`
- **状态**：`BLOCKED`（候选模式已编译并封装，尚未实机验证；需要先解决 144Hz 面板控制命令和设备连接）
- **ACK 源码树**：云端 `/hy-tmp/ack-61865-planA/src/kernel_common`，HEAD `c22205f6c5bc5c483d45ffd8d39340a505976a2a`
- **内核配置**：`CONFIG_DRM_PANEL_NOVATEK_NT36523=m`
- **本轮补丁**：[0010-drm-panel-nt36523-add-tb371fc-144hz-mode.patch](../../patches/ack-61865/0010-drm-panel-nt36523-add-tb371fc-144hz-mode.patch)

## 构建结果

在已有 ACK 6.18.65 增量输出目录中只重编译 `panel-novatek-nt36523.ko`。编译成功，输出 SHA-256 为 `fd77b7d436d5b8e31adde4174b235a058dbbd75a73c6eae57a5bbdd8b6473d3e`。modpost 对四个既有内核导出符号给出未版本化警告，模块仍成功链接。

模块已替换进现有 UFS 启动 ramdisk 并重打包。回读确认 kernel、DTB 和压缩 ramdisk 与封装输入逐字节一致，解包模块与构建输出哈希一致。`dtbo_a.img` 沿用现有已验证版本，SHA-256 `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`。

候选文件保存在被 Git 忽略的 `artifacts/2026-12-05/144hz-build-only/`，不进入普通 Git 历史：

- `boot_a.img`：61,911,040 字节，SHA-256 `e5d43e2607a5aef34207e1b5f673519c5565a06261e44216ab2c62ad79c25a26`
- `dtbo_a.img`：4,299,963 字节，SHA-256 `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`

当前验证等级为 `BUILD_ONLY`。DRM 模式候选为 2944×1840、HTotal 3490、VTotal 2050、像素时钟 1,030,248 kHz，等效 144 Hz。时序参考同机型 Linux 6.12 `TB371FC_MODE(144, 26)`，VFP 26、VSYNC 2、VBP 182，来源为 `oproskyrin/TB371FC-6.12` 提交 `d157b92721fbeeab823f56a677b3593babf3afe6`。原厂 DTBO 条目 2 与 7 均声明 `<120 144 60 30>`。

## 面板命令待核对

原厂 DTBO 还定义了独立的 DCS 参数命令：选择 page `0x10` 后，144Hz 命令写寄存器 `0xB3 = 0x00`，120Hz 命令写 `0xB3 = 0x40`。当前主线风格的 NT36532 驱动注册 DRM 模式并在初始化中发送面板固定初始化序列，但没有模式切换回调发送这组 `0xB3` 命令。现有补丁仅注册 144Hz DRM 时序，不能据此宣称 DDIC 实际运行在 144Hz。

下一步应检查原厂命令的调用条件，并为 ACK 6.18 双 DSI 路径实现与 modeset 协调的命令发送，再构建候选。只有面板命令和 DSI/PHY 时钟在实机上配合验证后，才能记录为 `DEVICE_VERIFIED`。当前未对设备刷写候选。

## 设备状态

本轮本机 `adb devices -l` 未发现在线设备；新云端 SSH 主机也未枚举到 USB ADB 或 Fastboot 设备。因此本轮没有设备产品信息、序列号、槽位或镜像写入记录。没有执行刷写或重启操作。
