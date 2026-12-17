# 120Hz 证据

## 原厂天马时序

文件：`host-work/board-reference/dtbo-dts/port-dtbo.2.dts`，`fragment@40`，节点 `qcom,mdss_dsi_panel_spinel_tianma_nt36532_dsc_3k_video`。

- 面板名：`nt36532 tianma 3k video mode dsi panel`
- 类型：`dsi_video_mode`，双 DSI（`qcom,dsi-ctrl-num = <0 1>`）
- 动态刷新：`dfps_immediate_porch_mode_vfp`
- 列表：`<0x78 0x90 0x3c 0x1e>` = 120 / 144 / 60 / 30
- 默认 timing@0：宽 `0x5c0` = 1472（单链，全宽 2944），高 `0x730` = 1840
- 水平：前廊 `0xc9` = 201，后廊 `0x3c` = 60，脉宽 `0x0c` = 12。全宽后与驱动一致：`hsync_start = 2944+402 = 3346`，`hsync_end = 3370`，`htotal = 3490`
- 垂直：后廊 `0xb6` = 182，前廊 `0x1a` = 26，脉宽 2，帧率 `0x78` = 120
- `vtotal = 1840+26+2+182 = 2050`
- DSC：版本 `0x11`，slice 高 20，slice 宽 `0x2e0` = 736
- pen 命令：144Hz 的 `0xB3 = 0x00`；**120 / 60 / 30 都是 `0xB3 = 0x40`**。所以 60 与 120 的差异在 VFP，不在这条 DCS

这是 DT 声明。test-122 已经在 ACK 上把 120Hz 静态扫描跑过，所以刷新率本身不是未验证的猜测。

## ACK 上已经发生的事

`patches/display/0002` 最初的模式是 OEM 前廊：`vsync_start = 1866`（1840+26），`vtotal = 2050`，`clock = 858540`。

test-123 的补丁 `patches/ack-61865/0004-panel-nt36523-60hz-vfp-control-123.patch` 改的是当时树上的数值，不是 1866：

- 120Hz 对照前：`vsync_start = 1916`，`vsync_end = 1918`，`vtotal = 2050`
- 60Hz：`3916 / 3918 / 4100`

`1916` 比 OEM 前廊多了 50 行，但 vtotal 仍是 2050，刷新率不变。test-122 用的就是这组 120Hz，静态 DSC 扫描活过 348 秒。test-120 的 DisplayManager 报过 `1840x2944@120Hz`。test-123 把 logcat 打成 `renderFrameRate 60.0`，冻结仍在，于是排除了“120Hz 带宽导致死机”。

之后 test-148 到 test-156 的桌面沿用这条 60Hz 模块链。知识库没有写过把 VFP 改回 120Hz。

算术：`858540 kHz / (3490 * 2050) = 120.000 Hz`，`/ (3490 * 4100) = 60.000 Hz`。`scripts/refresh_math.py` 检查这个等式。

## 不能当成 120Hz 已经恢复的东西

- `settings put system peak_refresh_rate`
- 伪造的显示属性
- 只改 Android 设置、不改 DRM mode

## 和触控、背光的关系

test-156 的触控在 `panel_prepared` 之后重载固件。120Hz 模式切换如果走到 unprepare/prepare，会再触发这条已有路径。本线不改 `nt36523_ts`。若切换后触控消失，回退面板模块，把现象交给触控执行线。

背光 test-155 已修好。本线补丁不包含 `tb371fc-ktz8866.c`。
