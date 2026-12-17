# 显示、GPU、背光和刷新率

- 控制器：Adreno 650、DPU 6.0、双 DSI、Novatek NT36523、KTZ8866 双背光。
- 来源：`patches/display/`、`patches/ack-61865/0007-drm-panel-nt36523-tb371fc-120hz-and-60hz-modes.patch`、`patches/ack-61865/0010-drm-panel-nt36523-add-tb371fc-144hz-mode.patch`、`docs/PORTING/58-2026-12-05-144HZ-MODE-CANDIDATE-BUILD.md`。
- 配置：DRM MSM、Adreno、DPU、DSI PHY、背光 Kconfig，板级 DTS 选择 Tianma 面板和 60/120/144 Hz modes。
- 有效修复：DPU 带宽上限、DSI 压缩宽度取整、KTZ8866 Android 亮度 ABI 和跳过重复寄存器写入。
- 复现：冷启动后检查 1840x2944、硬件合成、亮度 0/64/255、60/120/144 Hz 切换和屏幕唤醒。
- 跨 ROM：SurfaceFlinger、Composer HAL 和刷新率策略属于 ROM 层，内核只提供 DRM modes 和背光 ABI。
- 状态：显示/GPU、亮度和 144 Hz 有历史 `DEVICE_VERIFIED` 证据。
