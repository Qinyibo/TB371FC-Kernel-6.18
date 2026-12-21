# TB371FC Native Stage 1 只读验证

2026-12-20 23:03:06（北京时间） · Android 17 · ACK 6.18.65

播放链路已在外放运行时采到。四路 TFA9894 的启动音量步进及解除静音状态一致，tinymix 未提供四路独立增益读数。音效 XML 校验及 DPU 补丁适用性检查均通过。内屏当前输出 SDR。

## 连接与采样

- 首次 `adb devices -l` 仅有两条离线记录。恢复原配对无线调试后，原机唯一在线 transport 为 **15**。已核对本机身份、启动标识及 adbd，执行原脚本时显式传入 `-TargetArgs "-t 15"`，退出码 0。
- 先确认 pcm0p 为 RUNNING，再运行 `scripts/probe-audio-and-hdr-live.ps1`。主机只读查询，机主操作播放。未改动平板、音效配置、现有源码或分区。

## 正在播放的 PCM 与功放

| 读数 | 实测结果 |
|---|---|
| card0 / pcm0p / sub0 | RUNNING，RW_INTERLEAVED，S16_LE，48,000 Hz，4 通道 |
| 周期、缓冲 | 1,440 帧 / 5,760 帧，分别为 30 ms / 120 ms |
| AudioFlinger | AUDIO_DEVICE_OUT_SPEAKER，PCM 16 位，48 kHz，前左和前右双声道，左右平衡系数 1 和 1 |
| 效果链 | 所采输出线程显示 0 Effect Chains，不能据配置文件认定效果正在处理音频 |

系统混音输出和硬件 PCM 位于不同层。本次采样同时看到混音双声道和底层四通道。

原脚本的 tinymix 分支输出 `TINYM_NOT_FOUND`。复核发现 `/system/bin/tinymix` 存在，使用只读提权命令 `tinymix -D 0` 和默认卡查询均取得 TB371FCFirstTFA 的 1,184 项控件。编号 174 的 `PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1` 为 On。未发现可归属于四颗 TFA9894 的分路增益、开关或 vstep 控件，不能用耳机、ADC 音量替代。

| TFA9894 地址 | 音乐 profile | DSP vstep | DSP 启动返回值 | 解除静音返回值 |
|---|---:|---:|---:|---:|
| 15-0034 | 0 | 0 | 0 | 0 |
| 15-0035 | 0 | 0 | 0 | 0 |
| 15-0036 | 0 | 0 | 0 | 0 |
| 15-0037 | 0 | 0 | 0 | 0 |

四路驱动均记录 48 kHz、16 位，启动步进和开关动作对称。未实测各路模拟增益、响度或声学一致性。依据见 `pcm0p-hw_params-playing.txt`、`pcm0p-status-playing.txt`、`tinymix-card0-playing.txt`、`tfa-nodes.txt`、`tfa-and-spatializer.txt`、`audio-flinger-summary.txt`。

## Spatializer 与配置

实际库路径为 `/apex/com.android.hardware.audio/lib64/soundfx/libspatializersw.so`，版本路径为 `/apex/com.android.hardware.audio@1/lib64/soundfx/libspatializersw.so`。两处 SHA-256 均为 `1203bfc0b16bc9344070e5d7c13bd27c146e07086d3bacc1f66d81f6b263be84`。

| 字段 | 实机读取结果 | 取证位置 |
|---|---|---|
| 实现 UUID | `fa81a880-588b-11ed-9b6a-0242ac120002` | 库内唯一完整 UUID 字符串，偏移 0x12178，邻近 SpatializerSw。可见 getEffectImplUuidSpatializerSw |
| 类型 UUID | `ccd4cf09-a79d-46c2-9aae-06a1698d6c8f` | 依赖库 `/apex/com.android.hardware.audio/lib64/android.hardware.audio.effect-V4-ndk.so` 的 Descriptor::EFFECT_TYPE_UUID_SPATIALIZER，符号 0x540c0 处指向 0x108c0，按 LOAD 映射与字符串核对 |
| 描述符和入口 | `SpatializerSw::kDescriptor`、`getDescriptor`、`queryEffect`、`createEffect` | 对实机 ELF 执行 readelf 和 strings，未创建效果实例 |

实装与 Stage 1 XML 均见 spatializersw 库声明，未见相应的 effect 注册项。动态处理库也在同一 APEX 的 `lib64/soundfx/libdynamicsprocessingaidl.so`。依据见 `spatializer-elf.txt`、`spatializer-strings.txt`、`type-symbol.txt`、`dp-paths.txt`。

`scripts/verify-audio-effects-xml.py` 退出码 0。LF 换行，21 个库、18 个效果、2 个预处理引用、1 个设备效果。名称无重复，引用存在，UUID 格式有效。扬声器指向 `dynamics_processing`，UUID 为 `e0e6539b-1781-7261-676f-6d7573696340`。此项验证 XML 结构，不证明 HAL 已加载对应效果。

## HDR 与 DPU

- 内屏 2944×1840，采样时 144 Hz，色彩模式 NATIVE（0）。所列 60 / 120 / 144 Hz 均为 SDR，支持的 HDR 类型为空。依据见 `sf-hdr-summary.txt` 与 `display-hdr-summary.txt`。
- 已挂载的 TB371FC-Rescue-1219 构建树为 `/root/ack-net.A9YKhA/build/src`。Makefile 版本 6.18.65，配套 kernel.release 为 `6.18.65-tb371fc-android16-firststage`。
- **git apply --check 通过**。在上述源码根执行一次 `git apply --check E:\TB371FC-Repair-1219\native-stage1\patches\0001-drm-msm-dpu-enable-8bpc-pingpong-dither.patch`，Git 2.56.0.windows.4，退出码 0。未应用补丁，未验证显示效果。
- `drivers/gpu/drm/msm/disp/dpu1/dpu_encoder.c` 检查前后 SHA-256 都为 `86b928932ac86223e830a8ac57049c21761bea6d7c950d38584b402b9c254e2c`。完整命令结果见 `git-apply-check.txt`。
