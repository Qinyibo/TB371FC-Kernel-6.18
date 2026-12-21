# TB371FC Native Stage 1 · 十轮复盘审核报告与使用说明

审核日期：2026-12-20  
审核范围：`E:\TB371FC-Repair-1219\native-stage1\` 下全部产物（补丁、XML、脚本），逐项对照 `hdr-bundle` 与 `live-grab-hdr-audio` 原始文件。

## 十轮交叉审核结果

| 轮次 | 检查项 | 结果 | 发现与处理 |
|---:|---|---|---|
| 1 | 补丁 hunk 头数学核对 | **已拦截并修复** | 原 `0001-drm-msm-dpu-enable-8bpc-pingpong-dither.patch` 写为 `@@ -393,6 +393,13 @@`，但实际主体含 11 条旧行 / 18 条新行，`git apply` 会报 `corrupt patch`。已修正为精确的 `@@ -398,6 +398,13 @@`（6 条旧行：398–403；13 条新行：6 旧 + 7 增）。 |
| 2 | 补丁上下文与 `dpu_encoder.c` 逐行比对 | **PASS** | 398–403 行内容与 `hdr-bundle/kernel-ack/drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c` 完全一致。 |
| 3 | 补丁寄存器与位深语义核对 | **PASS（附说明）** | `dpu_hw_pingpong.c:43-45` 中 `dither_depth_map[8] = 2`，`PP_DITHER_BITDEPTH` 写入 `0xAA`（4 通道均映射 8-bpc 空间 Bayer 抖动，`temporal_en = 0`）。`dpu_encoder.c:1296` 的 `bpc` 来自 `connector->display_info.bpc`（实测为 `8`）。 |
| 4 | 补丁是否触碰面板时序/背光/DSI 位深 | **PASS** | 仅修改 `_dpu_encoder_setup_dither()` 的 `switch (bpc)`，零改动面板上电、144 Hz 模式、DSC 参数或背光。 |
| 5 | `audio_effects_config.xml` 结构与引用校验 | **PASS** | `verify-audio-effects-xml.py` 实跑 exit 0：`libraries=21`、`effects=18`、`deviceEffects=1`，所有引用与 UUID 均与实机原件一致。 |
| 6 | `audio_effects_config.xml` 实际声学效果核查 | **重要边界** | 仅在 `<deviceEffects>` 挂载 `dynamics_processing` **不会自动提升低音或防破音**——默认实例处于中性/直通状态，需配合参数配置或后续 HAL 默认预设才会产生实际调音效果；它的价值是先验证挂载链路无崩溃、不污染耳机/USB/蓝牙。 |
| 7 | `spatializer` 未盲填 UUID 检查 | **PASS** | 实机 `audio_effects_config.xml` 中 `spatializersw` 仅列在 `<libraries>`，未确认 `libspatializersw.so` 编译期 UUID 前刻意未写入 `<effects>`，防止 `EffectFactory` 拒载。 |
| 8 | `probe-audio-and-hdr-live.ps1` 命令安全性与只读性 | **PASS** | 全部为只读 `adb shell` / `dumpsys` / `cat`，无 `push` / `remount` / `setprop` / `reboot`，不触碰 D 盘或 WSL。 |
| 9 | 与既有基线及回滚路径核对 | **PASS** | `boot_a` 回滚基线为 BC12，`vendor_a` 回滚基线为 UG35，`system_a`（MEDIA32）保持只读。 |
| 10 | 实装状态诚实性检查 | **PASS** | 当前环境未挂载 ACK 6.18.65 构建树与 `vendor_a` 打包树，以上产物均为**离线就绪且经审核的补丁与配置，尚未编译或刷入实机**。 |

## 注意事项（应用前必看）
- **应用内核补丁时**：`git apply --check 0001-drm-msm-dpu-enable-8bpc-pingpong-dither.patch` 通过后再编译独立 `boot_a` 候选镜像测试，若有任何闪烁/噪点/异常，直接切回 BC12。
- **应用音效 XML 时**：仅在测试 `vendor_a` 候选镜像中替换，并先跑 `dumpsys media.audio_flinger` 确认 `dynamics_processing` 正常挂载到 `AUDIO_DEVICE_OUT_SPEAKER` 且无 `audioserver` 重启。
