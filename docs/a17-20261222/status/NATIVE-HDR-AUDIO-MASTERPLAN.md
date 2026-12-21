# TB371FC 原生开源音画完整工程方案（#23 HDR + 原生四扬声器音频）

生成日期：2026-12-20  
目标基线：Lenovo Xiaoxin Pad Pro 12.7 2023（`TB371FC` / `spinel`，SM8250-AC，Adreno 650）  
实装和逐步回退见 `BASELINE.md`。本轮由现场接手人优先推进 #23，核验后直接实装。
核心原则：**全开源、原生 AOSP 17 架构、零闭源杜比库、零假参数冒充、零屎山补丁、不碰故障 D 盘、每步保留对应回退镜像。**

---

## 一、已核实的硬件与软件真相（所有设计以此为唯一依据）

### 1.1 显示与 HDR（来自 `hdr-bundle`、`hdr-bundle-part2`、`live-grab-hdr-audio`）
- **原厂 ZUI 面板参数（Tianma & BOE 一致）**：
  - `qcom,mdss-dsi-bpp = <0x18>`（24-bit RGB888，8 bpc）
  - `qcom,mdss-dsc-version = <0x11>`（DSC 1.1），`slice_height = 20`，`slice_width = 736`，`bits_per_component = 8`，`bits_per_pixel = 8`
  - `qcom,mdss-dsi-panel-hdr-enabled` 已开启
  - `qcom,mdss-dsi-panel-hdr-color-primaries = <14500, 15500, 32000, 17000, 15500, 30000, 8000, 3000>`
  - 原始字段：`peak-brightness = 4200000 (0x401640)`、`blackness-level = 3230 (0xc9e)`
  - **结论**：原厂 HDR 并不是 10-bit DSI 传输，而是 **HDR10 元数据 + DPU/色彩引擎色调映射 + 抖动 → 8-bit DSC 1.1 面板**。
- **当前 ACK 6.18.65 + 实机状态**：
  - `dpu_6_0_sm8250.h` 已完整声明 `DSPP_0..3`、`DSC_0..3`、`INTF_1/2`（DSI）、8 个 SSPP 管道。
  - `dri0-state.txt` 实锤：`crtc[93]: crtc-0` 已绑定 `lm[0]=0, lm[1]=1, dspp[0]=0, dspp[1]=1`；UI 层 `AB24` 已走 UBWC（`modifier=0x500000000000001`）。
  - `dpu_hw_dspp.c` / `.h` 目前仅实现 `setup_pcc`（颜色矩阵），**缺少 `GC` / `GAMMA_LUT`**。
  - `drivers/gpu/drm/msm` 全局 **0 处** 挂接 `HDR_OUTPUT_METADATA`、`Colorspace`、`max_bpc`（实测 `DSI-1` 仅 7 个基础属性）。
  - `dsi_host.c:771-790` 的 `VID_DST_FORMAT` / `CMD_DST_FORMAT` 仅映射 `RGB888`/`RGB666`/`RGB565`（无 `RGB101010`）；DSC 编码块本身支持 8/10/12 bpc，但**没有原厂 10-bit 面板初始化指令依据**。
  - `minigbm/msm.c`（副本第 272–274 行）已给 `DRM_FORMAT_P010` 线性缓冲打开 `SCANOUT | HW_VIDEO_DECODER | TEXTURE | HW_VIDEO_ENCODER`；UBWC（第 294–295 行）当前仅加给 `NV12`。
  - `dumpsys-sf.txt` 确认：`EGL_EXT_surface_CTA861_3_metadata`、`EGL_EXT_surface_SMPTE2086_metadata` 及 `BT2020_HLG` / `BT2020_ITU_PQ` 的 RenderEngine 色调映射着色器**已存在于 SF 中**。
  - `dumpsys-sf.txt:394`：`HWC Support: wideColorGamut=false hdr10plus=false hdr10=false hlg=false dv=false metadata=0`。
  - `dumpsys-display.txt:77,146,256`：`mNits=null`、`mBrightnessNitsForDefaultDisplay=-1.0`、`mHdrBrightnessData=null`、`mSupportedColorModes=[0]`。

### 1.2 音频（来自 `0003/0004` 补丁、`live-grab-hdr-audio`）
- **硬件与固件**：4 颗 **TFA9894**（`codecs=4`，声卡 `TB371FCFirstTFA`，TDM 4 槽输出）；`init.tb371fc.audio.rc` 已加载 `snd-soc-tfa98xx.ko fw_name=tfa98xx_QS.cnt tb371fc_probe_only=0 qs_group=1`，`/vendor/firmware/tfa98xx_QS.cnt`（26,245 B）在位。
- **路由与旋转映射**：`/vendor/etc/mixer_paths_tb371fc.xml` 简洁干净（扬声器仅 `PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1 = 1`）；`SpeakerLayout.h` 已实现 `DEG_0/90/180/270` 四物理槽位动态旋转映射。
- **HAL 限制**：`StreamAlsaNonBlock.cpp` 当前硬性限制 `48 kHz stereo S16` 输入再镜像扩展为 4 槽 TDM。
- **音效服务现状**：`/vendor/etc/audio_effects_config.xml` 中 AOSP 原生 AIDL 音效库已全部预装（`dynamics_processing`、`equalizer`、`bassboost`、`virtualizer`、`loudness_enhancer`、`spatializersw`），但 `<postprocess>` 和 `<deviceEffects>` 全为空（被注释），且 `spatializersw` 仅写在 `<libraries>` 中、未在 `<effects>` 注册。

---

## 二、#23 原生开源 HDR 完整改造方案

### 架构目标（绝对不掺屎山）
打通 **输入不丢精度 → 色彩与伽马准确映射 → 输出诚实稳定**：
- 支持 **HDR10 / HLG**（可选后续评估 HDR10+）；
- **明确不做**：不塞杜比视界闭源库、不改假参数让 SF 盲报 `hdr10=true`、不盲改 NT36532 为 10-bit DSI。

### 阶段 1 · 内核 ACK 6.18.65：补齐 SM8250 DPU DSPP `GAMMA_LUT`（零面板时序风险）
- **目标文件**：
  - `drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dspp.h`
  - `drivers/gpu/drm/msm/disp/dpu1/dpu_hw_dspp.c`
  - `drivers/gpu/drm/msm/disp/dpu1/dpu_crtc.c`（标准 DRM CTM / `GAMMA_LUT` 挂接路径）
  - 对应 `dpu_hw_catalog.h` / `catalog/dpu_6_0_sm8250.h`（核对 `gc` / `gamma` 寄存器偏移与长度）
- **具体实现**：
  - 对照上游 `[PATCH v3] drm/msm/dpu: Add DSPP GC driver to provide GAMMA_LUT DRM property`（`patchew.org/linux/20251019-dpu-add-dspp-gc-driver-v3-1-840491934e56@izzo.pro/`）进行语义对齐与 6.18.65 适配；
  - 保留原有 `setup_pcc` 逻辑，新增 `setup_gc` / `GAMMA_LUT` 寄存器编程；
  - **禁区**：不改动 `panel-novatek-nt36523.c` 的上电/DSC/144 Hz 初始化序列，不改动背光驱动。
- **验收标准**：
  - `modetest` / 只读 DRM 探测确认 CRTC 挂出 `GAMMA_LUT`（及尺寸符合预期）；
  - `dmesg` 无 DPU underrun / timeout / 异常寄存器告警；
  - 写入线性与测试 Gamma LUT 肉眼/抓拍确认色阶平滑无闪烁、无花屏；
  - `drm_hwcomposer` 原先屏蔽的 `Missing optional GAMMA_LUT property` 告警自然消失。

### 阶段 2 · 重建干净的独立组件构建树（不碰故障 D 盘）
在健康磁盘的 Linux / WSL 环境中仅拉取与当前基线匹配的独立仓库（**无需重拉 200GB 全量 AOSP，不重编 `system_a`**）：
- `external/drm_hwcomposer`（合入现有 2 个板级补丁作为起点，逐行审计后演进）
- `external/minigbm`（合入现有 `minigbm-0001-sm8250-p010-linear.patch`）
- `hardware/interfaces/audio/aidl/default`（合入现有 `0003`、`0004` 补丁）
- 校验 `vendor_a` 编译输出仅替换目标模块，与 `MEDIA32`（`system_a`）保持完全接口兼容。

### 阶段 3 · `minigbm` + Venus 解码缓冲审计
- 在实际播放 4K HDR10（HEVC Main10 / `BT2020_ITU_PQ`）时核对 `P010` 缓冲实际分配路径与 modifier；
- 确认 `DRM_FORMAT_P010` 线性组合的 scanout/texture 零拷贝无花屏；
- 如 Venus 硬件编码/解码支持 `P010 + DRM_FORMAT_MOD_QCOM_COMPRESSED`（UBWC）且 DPU SSPP 实测接受，再按最小变更提交独立 patch 开启（单独验证，不与 HDR 上报混在同一个 commit）。

### 阶段 4 · `DisplayDeviceConfig` 亮度与 HDR 曲线配置（`vendor` 配置层）
- 解决 `mNits=null`、`mBrightnessNitsForDefaultDisplay=-1.0`、`mHdrBrightnessData=null`；
- 基于实机背光档位与面板亮度实测（如有条件用色度计/亮度计实测；无仪器时保守采用已验证的 SDR/HDR 安全曲线，不虚标 1000+ nits）；
- 配置标准 AOSP `DisplayDeviceConfig` XML，提供真实的 `backlight ↔ nits` 映射、合理的 `hdrBrightnessData`（禁止盲填导致高光过曝或暗部死黑）。

### 阶段 5 · `drm_hwcomposer` 原生 HDR10 / HLG / 色彩模式贯通
**前提**：阶段 1（`GAMMA_LUT`）与阶段 4（亮度曲线）已通过实机验证。
- 审计 `DrmConnector.*`、`HwcDisplay.*`、`CompositionPlanner.*`、`DrmAtomicStateManager.*`；
- 仅在 **面板/DPU 确实具备对应色彩映射能力** 时，按 AOSP 标准 AIDL HWC3 接口上报：
  - `ColorMode`（例如 `NATIVE` / `SRGB` / `DISPLAY_P3` 与真实矩阵/色域对应，不做空壳枚举）
  - `HdrType`（仅在确认 `BT2020_ITU_PQ` / `BT2020_HLG` 色调映射不发灰、不过曝时上报 `HDR10` / `HLG`；**绝不虚报 `DOLBY_VISION`**）
- 移除 `drm_hwcomposer-0001` 中仅为掩盖缺口而写的“忽略默认色彩空间/静默吞日志”补丁，回到干净可上游化的实现；
- **最终验收矩阵**（均需实机过）：
  1. `BT2020_ITU_PQ` 4K HDR10 视频：颜色准确、高光有层次、暗部不死黑、肤色正常；
  2. `BT2020_HLG` 视频：亮度过渡自然；
  3. SDR / HDR 同屏切换（PIP、通知栏下拉）：SDR UI 不过饱和、不闪烁；
  4. 144 Hz / 120 Hz / 60 Hz 模式切换无黑屏、无 underrun；
  5. 休眠唤醒与外接 DP（`DP-1`）热插拔正常。

---

## 三、原生开源四扬声器音频完整改造方案

### 架构目标
**不装 JamesDSP / 第三方 App、不碰杜比 Atmos 闭源库**，直接基于 `4× TFA9894` + `A17 AIDL Audio HAL` + **AOSP 原生开源音效框架**做到耐听、饱满、防破音、有原生空间音频。

### 阶段 A · 核实硬件底子与运行中格式（零代码改动）
- 在实机**正在播放音乐/视频时**采集一次：
  - `/proc/asound/card0/pcm0p/sub0/hw_params`（确认当前实际跑到 `S16_LE` 还是其他格式、period/rate）
  - `tinymix` 完整状态（核对 4 颗 TFA9894 的增益、保护、模式开关是否对称）
- 校验 `/vendor/firmware/tfa98xx_QS.cnt` 是否为原厂一致的 4 功放保护/校准容器。

### 阶段 B · 打通 `/vendor/etc/audio_effects_config.xml` 原生音效链（零 C++ 改动，立竿见影）
- 在 `<effects>` 中注册已预装的开源 **`spatializersw`**（对应 `libspatializersw.so`），并在 `<audio_policy>` / 配置侧核实系统设置可正确枚举原生 `Spatializer`（主要服务耳机/USB/蓝牙双耳渲染）；
- 启用 `<deviceEffects>` 节点，针对 **`AUDIO_DEVICE_OUT_SPEAKER`** 挂载 AOSP 原生 **`dynamics_processing`**（多段均衡 + 多段动态压缩 + 砖墙限幅器）；
- 调音原则：**克制、耐听、防破音**——轻补中低频厚度、保留人声清晰度、限制大音量削波，不加夸张假混响。
- 注意：**仅作用于内置扬声器**，不影响耳机/蓝牙/USB DAC 的直通还原。

### 阶段 C · `StreamAlsaNonBlock` 高位深余量与声道整洁化（在独立音频 HAL 树完成）
- 核对 `snd-soc-tfa98xx` 内核驱动与 `TB371FCFirstTFA` DAI 实际支持的采样格式（`S16_LE` / `S24_LE` / `S32_LE`）；
- 若底层驱动支持 24/32-bit，将 `StreamAlsaNonBlock.cpp` 的硬编码 `S16` 改为支持高位深输出，给内部软件混音与 `dynamics_processing` 留出充足动态余量；
- **完整保留**现有的 `SpeakerLayout.h`（`DEG_0/90/180/270` 四物理槽位动态旋转映射），确保横竖屏翻转声道始终正确；
- 所有改动保持小粒度、独立 commit，零额外常驻进程、不修改 `system_a`。

---

## 四、统一执行节奏与风险控制

1. **并行不冲突**：
   - 线 1（立竿见影，零内核风险）：音频阶段 A → 阶段 B（改 XML 验证原生 `spatializer` + 外放 `deviceEffects`）；
   - 线 2（核心硬骨头）：HDR 阶段 1（ACK 6.18.65 合入 SM8250 DSPP `GAMMA_LUT`）→ 编译独立 `boot_a` 候选镜像测试（从当前已验 boot 增量构建并保留原镜像）。
2. **随后重建干净的组件构建树**：拉取独立 `drm_hwcomposer` / `minigbm` / `audio/aidl/default`（不碰故障 D 盘），完成 HDR 阶段 3–5 与音频阶段 C，打包新 `vendor_a` 候选镜像测试（回退到本步之前的 vendor）。
3. **三条红线不变**：
   - 以 `BASELINE.md` 记录的 MEDIA32 为当前核对基准。
   - 不碰故障 D 盘与未挂载的历史 `ext4.vhdx`；
   - 每一个功能单独一个干净 commit、单独一组实机验收日志，达不到就回滚，不留临时绕过代码。
