# 2026-11-29 · test-073 系统 DMA-BUF 堆与 Android 缓冲区对照

## 离线校验

- 从 064 的配置和主线 `msm` 路径构建 Linux 6.18.64，与 072 复用 board DTB、cmdline 及 TF 卡载荷。同次构建并校验 SD、KTZ8866、Tianma 模块、`Module.symvers` 和 Image。
- 打开 `DMABUF_HEAPS` 和 `DMABUF_HEAPS_SYSTEM`，CMA 堆保持关闭。上游两个隐藏配置 `TEE_DMABUF_HEAPS` 与 `OPTEE_STATIC_PROTMEM_POOL` 随依赖启用。配置差异由构建脚本逐项核对。
- Linux ioctl 探针核对分配、CPU 同步与数据回读，再经 `renderD128` 进行 PRIME 导入。Android 探针使用 `AHardwareBuffer_allocate`，原样请求 072 中失败的 128×128、usage `0x300` 及 2944×1840、usage `0x1b00`。

## 已出镜像

`outputs/tb371fc-linux618-android16/local-test-073-system-dma-heap/tb371fc-android16-firststage.img` 为 80,601,088 字节，SHA-256 `0d6760914eb0591ea2691cab93a0caa11081fdf6866e896d43c78e74413d0821`。R108 boot v2 解包校验通过，目标分区容量 104,857,600 字节。

## 真机通过

- 核对同机原 TWRP 备份、`<DEVICE-SERIAL>`、`spinel`、A 槽及解锁后，仅刷 `recovery_a`。八核、六个 UFS LUN 只读、CDC、TF 卡载荷校验与认证 ADB 通过。继续使用原 `vendor-072.raw`，无需再写卡。
- `/dev/dma_heap` 在采样时只出现名为 `system` 的堆。设备节点为 `0444 system:system`，标签 `dmabuf_system_heap_device`。探针以只读方式打开堆，以 UID 1000、GID 1003 成功分配 65,536 与 21,667,840 字节，完成 CPU 数据回读和 MSM PRIME 导入。测试时 SELinux permissive，HAL 域在 enforcing 下的权限留待整栈验收。
- 开源 Composer 继续注册，DSI connector 报告 `connected`、2944×1840，背光读数 128。主动经认证 ADB 回到同机 Bootloader Fastboot。073 在 `recovery_a`，TF 卡在平板，原 TWRP 备份留主机。

## 待验收

同次启动的 Android `AHardwareBuffer_allocate` 对两种请求均返回 5，AIDL Allocator 未注册，`sys.boot_completed` 为空。内核的通用 DMA-BUF API 已有真实导入证据，接入匹配的 Allocator／Mapper 后复用探针验证框架分配，再测 EGL 和真正的屏幕内容。当前 GSI 包含 ANGLE EGL/GLES 库，实际属性仍为 `ro.hardware.egl=adreno`。软件或 Mesa 渲染路径仍需独立验证。

[镜像、设备节点、真机探针与回退证据](../../evidence/los23/local-test-073-system-dma-heap/)
