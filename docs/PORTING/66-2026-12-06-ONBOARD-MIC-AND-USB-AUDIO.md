# 66. 板载麦克风录音（WCD938x AMIC1 + TX_CODEC_DMA_TX_3）与 USB-C 音频驱动集成验收

- 日期：2026-12-06（CST）
- 验证层级：
  - 板载主麦克风录音（内核驱动 + SoundWire WCD938x + Android Audio HAL）：`DEVICE_VERIFIED`
  - USB-C 数字音频驱动（`snd-usb-audio.ko`）：`PARTIAL`（冷启动模块加载已验收，物理 USB-C 耳机待接入实测）
- 目标设备：`device-01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- 脱敏原始证据：[2026-12-06-onboard-mic-and-usb-audio-verified.txt](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/evidence/android/2026-12-06-onboard-mic-and-usb-audio-verified.txt)

## 一、根因排查与硬件通路真相

1. **初始误区排除**：
   - 先启用 `pinctrl-sm8250-lpass-lpi.ko` 与 `VA_CODEC_DMA_TX_0`（`lpass-va-macro`）录 `DMIC0..DMIC5`，虽然 `VA_MCLK` / `MIC BIAS1` / `DMIC2 Pin` 全线 DAPM 上电，但后半段波形始终衰减为全 0；对 `TX_MACRO` 直连 `DMIC0..DMIC5` 同样在 0.5 秒高通滤波瞬态后归零，确认 TB371FC 未接 LPASS 直连 DMIC。
2. **WCD938x SoundWire 物理芯片与 AMIC1 通路实锤**：
   - 在 DTB 中启用 `rxmacro@3200000`、`txmacro@3220000`、`soundwire@3210000`（`wcd9380-rx@0,4`）、`soundwire@3230000`（`wcd9380-tx@0,3`）与根节点 `audio-codec`（`qcom,wcd9380-codec`，`reset-gpios = <&tlmm 32 GPIO_ACTIVE_LOW>`，`vdd-buck/rxtx/io = <&vreg_s4a>`，`vdd-mic-bias = <&vreg_bob>`，`micbias1..4 = 1.8V`）后，实机成功枚举绑定：
     - `wcd938x_codec audio-codec: bound sdw:2:0:0217:010d:00:4`
     - `wcd938x_codec audio-codec: bound sdw:3:0:0217:010d:00:3`
   - 接入 `TX_CODEC_DMA_TX_3`（port `120` = `0x78`，`codecs = <wcd938x 1>, <swr2 0>, <txmacro 0>`，配合 `snd-soc-qcom-sdw.ko` 的 `qcom_snd_sdw_*` 生命周期回调）并补齐 `AMIC1..5` / `ADC1..4_OUTPUT` DAPM 路由后，打开 `TX0 MODE = ADC_NORMAL` + `ADC1 Switch = 1` + `ADC1_MIXER Switch = 1` + `TX SMIC MUX0 = ADC0` + `TX DEC0 MUX = SWR_MIC` + `TX_AIF1_CAP Mixer DEC0 = 1`，通过四扬声器并发播放 880 Hz 正弦波的声学闭环 DFT 实测：
     - **`AMIC1`（`ADC1`, `Vol=6`, `TX_DEC0=84`）信噪比达 `+82.9 dB`**（`tone@880Hz=3563.7`, `noise=0.3`, `peak=3736`, `rms=2523.9`），同时证实四扬声器播放与 `AMIC1` 录音支持全双工并发工作。

## 二、代码与构建改动清单

1. **打包脚本与 DTB / 模块集成（[pack-ack618-ufs-cloud.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/scripts/los23/native/pack-ack618-ufs-cloud.sh)）**：
   - 修正 `pinctrl-sm8250-lpass-lpi.ko` 拼写并新增 `snd-soc-lpass-macro-common.ko`、`snd-soc-lpass-va/rx/tx-macro.ko`、`soundwire-bus.ko`、`soundwire-qcom.ko`、`snd-soc-wcd938x-sdw.ko`、`snd-soc-wcd938x.ko`、`snd-soc-qcom-sdw.ko`、`snd-usb-audio.ko` 至 ramdisk `adsp-mods`；
   - DTB 新增 `q6afe/dais/dai@6e`（`VA_CODEC_DMA_TX_0`）、`q6afe/dais/dai@78`（`TX_CODEC_DMA_TX_3`）、`q6asm/dais/dai@1`（`MultiMedia2` capture），以及 `rxmacro`/`txmacro`/`swr1`/`swr2`/`wcd9380-codec` 节点。
2. **Machine 声卡驱动（[tb371fc_firstcard_listen.c](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/tools/audio/qs/tb371fc_firstcard_listen.c)）**：
   - 在不改动现有四扬声器 `MultiMedia1` / `PRIMARY_TDM_RX_0` 链路的前提下，扩展为 5 条 DAI link，新增 `MultiMedia2` capture 前端与 `TX_CODEC_DMA_TX_3`（`wcd938x` + `swr2` + `txmacro`）后端及 `qcom_snd_sdw_*` 回调，并按原厂路由表配置 `AMIC1..5` 与 `TX SWR_ADC0..3` DAPM 路由。
3. **32 位 Android Audio HAL（[qs_pcm.c](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/tools/audio/qs/qs_pcm.c)、[qs_audio_hw.c](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/tools/audio/qs/qs_audio_hw.c)）**：
   - 新增 `tb_q6_open_cap` / `tb_q6_read_cap` / `tb_q6_close_cap`，使用独立互斥锁 `q6_cap_lock`（与播放锁解耦，支持全双工），自动配置 `AMIC1` 路由并从 `pcmC0D2c`（48 kHz / 1ch / S16_LE）采集，内置任意采样率线性重采样与单/双声道适配，并在 `in_standby` / `adev_close_input_stream` 自动关闭 `ADC1` 与 `MIC BIAS1` 省电；
   - 交叉编译为 32 位 ARM ELF `audio.primary.kona.so`（SHA-256 `b8ad8391799a96d57ede2d7512f203e4e1df1cc0ce2dcf320e1d3cd1c2be5d81`，移除对 `/proc/asound/card0/id` 的权限依赖，直接通过 `mixer_open(0)` + `MultiMedia2 Mixer TX_CODEC_DMA_TX_3` 校验声卡，硬件 `period_size=1024`，`ADC1 Volume=12`，依赖与原版一致：`libc.so` / `libdl.so` / `liblog.so` / `libm.so`）。
4. **FUSE 内部共享存储修复（`fs/fuse/fuse.ko`）**：
   - 排查 LineageOS 系统录音机点击录音闪退（`java.lang.Exception: Null external files dir`），定位到 `CONFIG_FUSE_FS=m` 未打入首阶段 ramdisk 导致 `vold` 报 `Failed to open /dev/fuse`、`emulated;0 unmountable`；将 `fs/fuse/fuse.ko` 加入 `adsp-mods` 首位后，冷启动自动创建 `/dev/fuse` 并挂载 `/storage/emulated/0`。

## 三、冷启动零干预终验结果

- `boot_a.img` SHA-256：`43a8e861190cf7b8d536f989415fb09db4ed86513ce3fd319ccb5f40d87acb2f`
- `vendor-ufs.raw` SHA-256：`197a60284d631571f32110623f29062f13c7fb5a5171a7b626b4989eef8960a6`
- `super.img` SHA-256：`9656513fac6a3b892e5f64c63bb11d5b948776278e8737704f5cf657c2e329dd`
- 冷启动免手动干预即自动完成：
  - `fuse` 模块加载、`/dev/fuse` 就绪、`sm list-volumes all` 显示 `emulated;0 mounted null`，`/storage/emulated/0` 完整可写；
  - `TB371FCFirstTFA`（5 links / 4 codecs）注册，`00-00 MultiMedia1 playback 1` 与 `00-02 MultiMedia2 capture 1` 同时在线；
  - `audio.primary.kona.so`（`b8ad8391...`）直接映射进 `android.hardware.audio.service`；
  - LineageOS 23 系统录音机（`org.lineageos.recorder`）实录 `3.50s` 44.1 kHz 双声道 WAV（`nonzero=307682/308696, peak=5933, rms=364.0`），用户确认波形跳动正常；
  - `snd_usb_audio`、`snd_hwdep`、`snd_usbmidi_lib` 自动加载；
  - 51 项传感器、磁吸键盘霍尔合盖、`schedutil` + `cpuidle`、USB OTG `role-switch` + `exfat`、8 GB 内存全线零回归。
- 附记（非音频问题）：录音机停止弹窗瞬间偶发卡顿已从 `dmesg` 定位为 144Hz 多层合成触发 DPU 带宽上限检查 `[dpu error]exceeds bandwidth: 16686121kb > 16600000kb`（`crtc90 failed performance check -7`），留待 144Hz 显示驱动调优 `max_bw_high`。
