# 59 - TB371FC 天马 144Hz 候选实机记录

- 日期：2026-12-05（北京时间）
- 设备：`device01`，Fastboot 确认 `product: spinel`、`current-slot: a`、`unlocked: yes`
- 状态：144Hz 功能经用户实机确认，范围为 `DEVICE_VERIFIED`（用户现场反馈）。原要求的自动取证与完整回归范围为 `PARTIAL`。
- 工作区基线：`4d21780ab87e388db7c8ebedd662e78162ab1a90`
- 云端内核源码 HEAD：`c22205f6c5bc5c483d45ffd8d39340a505976a2a`，沿用已验收板级工作树。在该工作树上依次应用 [0010](../../patches/ack-61865/0010-drm-panel-nt36523-add-tb371fc-144hz-mode.patch)、[0011](../../patches/ack-61865/0011-drm-msm-dsi-set-tb371fc-panel-refresh-rate.patch)。

## 原厂时序及 ACK 路径

本机原厂回读 DTBO SHA-256 为 `fddb6b6a128341c83679e5154520c0ba73cfd3728399acb8c92108c6d211bdf6`。取 Android DTBO 表第 2、7 项并用 `dtc -I dtb -O dts` 反编译。两项中的 `nt36532 tianma 3k video mode dsi panel` 节点均声明 `<120 144 60 30>` 和 `dfps_immediate_porch_mode_vfp`。唯一显式 `timing@0` 是 120Hz，单链路 1472×1840，HFP/HSYNC/HBP 为 201/12/60，VFP/VSYNC/VBP 为 26/2/182。144Hz 候选保留这些 porch 并采用同机型 Linux 6.12 参考提交 `d157b92721fbeeab823f56a677b3593babf3afe6` 的 1,030,248 kHz 全模式像素时钟。60Hz 沿用 858,540 kHz 和长 VFP。

原厂 `qcom,mdss-dsi-dispparam-pen-{60,120,144}hz-command` 均为 LP 模式 DCS long write，顺序为 `ff 10`、`fb 01`、`b3 <value>`，144Hz 为 `00`，120/60Hz 为 `40`。这些属性可证明 payload，原厂运行时的调用条件未知。ACK 由 DSI bridge 在面板 prepare 完成、DPU 第一次 video kickoff 前触发。经 DSI1 触发同步 DMA 分发到双链路。ACK 按 adjusted mode 计算每链路 DSC 时钟并执行 DSI OPP 校验。

SM8250 的 DPU 校验原本按完整 pixel clock 加 5% 后折半，144Hz 候选需要 540.88 MHz，超出设备树的 460 MHz 核心 OPP。0011 仅对这条 TB371FC 双 mixer 模式按运行时主动像素公式计算，`2050 × 2944 × 144 × 1.05 ÷ 2 ≈ 456.27 MHz`，并保留实际核心时钟上限检查。

## 构建与封装

Clang 22.0.2（Android r596125，LLVM 提交 `de03d430485c884861198b25459851f429cbdbad`）。在云端指定 `O=/hy-tmp/ack-61865-planA/out ARCH=arm64 LLVM=1 LLVM_IAS=1`，编译 `Image.gz` 和 `drivers/gpu/drm/panel/panel-novatek-nt36523.ko`，随后执行 `SKIP_VENDOR=1` [打包脚本](../../scripts/los23/native/pack-ack618-ufs-cloud.sh)。有效配置为 `CONFIG_DRM_MSM=y`、`CONFIG_DRM_PANEL_NOVATEK_NT36523=m`、`CONFIG_MODVERSIONS=y`，配置文件本地保存在该候选目录。镜像验证构建阶段为 `BUILD_ONLY`，boot header v2，封装回读通过。modpost 有四项既有符号版本警告。

| 文件 | SHA-256 |
| --- | --- |
| `boot_a.img`，61,911,040 B | `d4174496cc970cc9b17c5be01edb36f99d48bd247b59f222b6d2a93333bc88a2` |
| `Image.gz` | `55deb1c10836169d4f1174e1fee4c1e8c215db470fba5abcf0c0604cfa7bb7b8` |
| `panel-novatek-nt36523.ko` | `7fd4597c381d9d342d9b8dda986a88d7253569eb522e22c5c98b6fe39fa2e891` |
| `dtbo_a.img`，与基线一致 | `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8` |
| `nt36523_ts.ko`，与基线一致 | `684a2025dd7528693287750e5318d2ee9cd54d8ce9db46db61881967ecc482a0` |
| 有效 `.config` | `511e1cce230dc23f166dc21fa6a046725c2de2dbddc0af0608f7bcf60d78f734` |

云端封装运行目录为 `ufs-pack/run-20261205-220019`。本地镜像位于 `artifacts/2026-12-05/144hz-tianma/`。与云端已验收基线 `ufs-pack/run-20261205-204137` 对比，嵌入 DTB 和 DTBO 字节一致，139 个 ramdisk 条目的文件内容哈希仅面板模块变化。

## 实机原始证据

22:01:56 仅刷写 `boot_a` 并重启。Fastboot 尝试读取 super 首 MiB 的探测返回 `remote: 'unknown command'`，随后 `Sending 'boot_a'`、`Writing 'boot_a'`、`Rebooting` 均返回 `OKAY`。

```text
Linux localhost 6.18.65-tb371fc-android16-firststage+ #9 SMP PREEMPT Sat Dec  5 21:59:45 CST 2026 aarch64 Toybox
ro.boot.slot_suffix=_a
sys.boot_completed=1
mWakefulness=Awake
supportedRefreshRates [120.00001, 144.00002, 60.0]
mActiveModeId=1
activeMode={id=0, hwcId=2, resolution=2944x1840, vsyncRate=120.00 Hz, ...}
SurfaceFlinger --latency: 8333333
[    2.979051] msm_dsi ae96000.dsi: TB371FC Tianma 120 Hz: DCS B3=0x40
[   17.731323] msm_dsi ae96000.dsi: TB371FC Tianma 120 Hz: DCS B3=0x40
```

首次 `dmesg` 快照未匹配 DSI/DPU timeout、underrun、failed 或 error。随后确认面板、触控、I²C HID、hid-multitouch 模块已加载。22:03:49 主机 USB 树已无平板，ADB 和 Fastboot 列表为空。首条自动切频命令在 ADB 连接阶段返回 `adb: no devices found`，根因待查。

用户随后确认「144 正常工作」。现场操作步骤及准确时间未提供。144Hz 的 SurfaceFlinger active mode、VSync 周期、DPU trace 和切频后的 `dmesg` 尚无抓取记录。60/120/144Hz 双向切换和触控、手写笔、键盘及 41 项传感器的完整回归待验证。

USB 恢复后可运行[切频取证脚本](../../scripts/los23/host/test-tianma-refresh.sh)。脚本记录 SurfaceFlinger active mode、DisplayManager mode ID、VSync 周期、可用的 DPU trace 和 DDIC 命令发送日志，并恢复测试前的刷新率设置。测试使用的[完整有效配置](../../configs/tb371fc-ack61865-tianma-144hz.config)随报告保留。
