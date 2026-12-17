# 2026-11-29 · test-072 正式 vendor 命名空间的开源 Composer

## 离线校验

- 沿用 test-064 的 Image、DTB、cmdline 和模块。新 initramfs 只改变 TF 卡上的 vendor 文件选择、载荷哈希及 vendor 抽样。system 与 data 保持同一哈希，原有 `vendor.raw` 留在卡上。
- 以 test-071 的 Composer v4 ARM64 产物重打包诊断 vendor，新增同一版本的 init 和 VINTF 配置，移除原厂 Composer 的服务配置及其声明。SDK 36 图形库放在专用目录。读回核对 2,779 项 vendor 文件、符号链接、权限及标签。
- TF 卡版 `vendor-072.raw` 为 528,048,128 字节，SHA-256 `c2c8500f6eae0211ae504116325a6c34207351709f4bc983b39366625ac84735`。独立读卡器核对同一张卡后仅新增该文件，完成完整 SHA-256 回读并卸载。

## 已出镜像

`outputs/tb371fc-linux618-android16/local-test-072-open-composer-vendor/tb371fc-android16-firststage.img` 为 80,592,896 字节，SHA-256 `80d278737ef19c68a500ccf0457a685772df3f388f9f0ee387438eb2be21f33e`。Android boot v2 两阶段解包校验通过，目标 `recovery_a` 容量 104,857,600 字节。

## 真机通过

- 核对 `<DEVICE-SERIAL>`、`spinel`、A 槽、解锁和同机备份后，仅刷 `recovery_a`。R108 CDC、八核、六个 UFS LUN 和 97 个块节点只读、TF 载荷校验及 Android 16 认证 ADB 通过。主机的 ADB 5038 服务启动时缺少 libusb，改用启用 libusb 的 5039 服务取得同机认证连接。SELinux 为 permissive。
- 经 ADB 请求 init 启动 `vendor.hwcomposer-3`。确认 `android.hardware.graphics.composer3.IComposer/default` 已注册，进程以 `hal_graphics_composer_default` 域、`system` 用户持续运行，多次查询为同一 PID。进程映射确认使用 `/vendor/lib64/tb371fc-graphics` 内的 `libdrm.so`、`libui.so`、`libc++.so` 及 Composer v4 库。此轮的服务由测试命令按需启动，自动启动留待完整图形栈验证。
- `DSI-1` 报告 `connected`、`enabled`，模式 2944×1840，背光读数 128。开源 Composer 的日志也记录主显示的 DSI 管线。Android 侧对 `renderD128` 执行真实 MSM ioctl，读到 Adreno 650（GPU ID `0x28a`）、芯片 ID `0x6050002` 和 GPU 时间戳。本轮 GPU 验收覆盖设备初始化与查询。
- 取证后以认证 ADB 主动回同机 Bootloader Fastboot。072 仍在 `recovery_a`，TF 卡留在平板，原 TWRP 备份仍在主机。

## 待验收

`GraphicBufferAllocator` 对 2944×1840（usage `1b00`）和 128×128（usage `300`）分配都返回 5，紧接着 SurfaceFlinger 的 RenderEngine 报 `output buffer not gpu writeable` 并退出。AIDL Allocator 未注册，SurfaceFlinger、Zygote 循环重启，`sys.boot_completed` 仍为空。下一轮用匹配的 Allocator／Mapper 验证创建、映射、GPU 写入和 KMS 导入，再测桌面、左右半屏及触控。

[设备身份、注册、分配失败、GPU 和 Fastboot 证据](../../evidence/los23/local-test-072-open-composer-vendor/)
