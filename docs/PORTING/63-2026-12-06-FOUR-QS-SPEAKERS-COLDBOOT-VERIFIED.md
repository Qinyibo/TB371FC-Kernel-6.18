# 63. ACK 6.18.65 + Android 16 四扬声器（4× TFA9894 QS）复现与冷启动持久化验收

- 日期：2026-12-06（CST）
- 验证层级：`DEVICE_VERIFIED`（实机 `device-01`，Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`，含用户亲耳听音确认）
- 参考来源分支：`origin/collab/qs-standalone`（`a470c4e`）、`origin/collab/integrated-qs`（`46845ab`）
- 脱敏原始证据：[2026-12-06-four-qs-speakers-coldboot-verified.txt](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/evidence/android/2026-12-06-four-qs-speakers-coldboot-verified.txt)

## 一、复现集成的完整 5 件套

1. **QDSP6 AFE Primary TDM 控制补丁**：
   - 将 [ack618-q6afe-tdm-controls.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/tools/ack-workflow/ufs-native-281/audio-r2/ack618-q6afe-tdm-controls.patch) 应用到 ACK 6.18.65 内核树并重编 `q6afe.ko` 与 `q6afe-dai.ko`，支持解析 `qcom,tdm-data-out`、`qcom,tdm-invert-sync`、`qcom,tdm-data-delay`。
2. **TFA9894 QS 物理功放驱动（`snd-soc-tfa98xx.ko`）**：
   - 基于锁定上游 `oproskyrin/TB371FC-6.12@d157b92721fbeeab823f56a677b3593babf3afe6` 的 `0003-wip-ASoC-codecs-add-support-for-TFA98xx-based-on-dow.patch`（SHA-256 `9d5ca9bf...`）与 `tfa98xx-mtp-guard.py`（SHA-256 `57b07505...`，永久拦截 KEY2 解锁与 MTP 写回）；
   - 叠加 [0002-tb371fc-require-explicit-stock-speaker-calibration.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/tb371fc/diagnostic/0002-tb371fc-require-explicit-stock-speaker-calibration.patch)、[0004-tfa9894-lock-tb371fc-enumeration-output.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/tb371fc/diagnostic/0004-tfa9894-lock-tb371fc-enumeration-output.patch)、[tb371fc-qs-locked-android-overlay.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/evidence/audio/tb371fc-qs-locked-android-overlay.patch)、[TB371FC-four-seq-tfa.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/tb371fc/audio-qs-sequential/TB371FC-four-seq-tfa.patch) 与 [group-tfa.patch](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/patches/tb371fc/audio-qs-group/group-tfa.patch)，保留完整出厂校准门控、串行 DSP 启动、四芯片同步 unmute 与异常全组 mute 保护。
3. **四扬声器 Machine 声卡模块（`tb371fc_firstcard_listen.ko`）**：
   - 完整归档源码：[tb371fc_firstcard_listen.c](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/tools/audio/qs/tb371fc_firstcard_listen.c)，注册声卡 `TB371FCFirstTFA`，支持 `qs_group=1 permit_test_pcm=1 android_media=1`，固定 48 kHz / 4ch / S16_LE / 32-bit TDM 4-slot。
4. **32 位 ARM Android Audio HAL（`/vendor/lib/hw/audio.primary.kona.so`）**：
   - 基于 [qs_audio_hw.c](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/tools/audio/qs/qs_audio_hw.c) 与 [qs_pcm.c](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/tools/audio/qs/qs_pcm.c) 交叉编译为 32 位 ARM ELF（SHA-256 `4c88a253...`），实时将立体声 `L/R` 交织为 `L/R/L/R` 并自动开关 `PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1`。
5. **DTB + 冷启动免手动打包集成（[pack-ack618-ufs-cloud.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/scripts/los23/native/pack-ack618-ufs-cloud.sh)）**：
   - 禁用占用 GPIO117/118 的 `/soc@0/geniqup@9c0000/serial@988000`；
   - 创建 `service@4/dais/dai@18`（Primary TDM RX）与 `service@7/dais/dai@0`（ASM `MultiMedia1`, `direction=<2>`），通过 [port-qs-diagnostic-pinmux.py](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/scripts/los23/native/port-qs-diagnostic-pinmux.py) 绑定 `pri-mi2s-active-state`；
   - 启用 `i2c@884000/tfa98xx@{34..37}` 并配置原厂 `reset-gpio`（115/117/118/116）与 `reset-polarity=<1>`；
   - 校验并集成 `/vendor/firmware/tfa98xx_QS.cnt`（SHA-256 `a3f64160...`）、两个 `.ko` 模块、32 位 `audio.primary.kona.so`（同时清除旧 `tb371fc-planA-boot.sh` 对 `audio.primary.kona.so` 的 stub bind mount）及 `/vendor/etc/init/init.tb371fc.audio.rc` 开机自动加载。

## 二、冷启动实机验收结果

- `boot_a.img` SHA-256：`9b9ad6b84508aed35d25cdc79aea319ebab4298464a4f3dea6e51ffeb786ef09`
- `vendor-ufs.raw` SHA-256：`832fe720200f67bf40fe0e7fab90bfbb60db89adebca8110faf9211f70fdb86f`
- `super.img` SHA-256：`7fc0ed19248f6e44351af12b0f113d0a84369d4f0d3404157e2911709f491448`
- 冷启动免手动即完成 `TB371FCFirstTFA` 声卡注册、`audio.primary.kona.so`（`4c88a253...`）加载、4 颗 TFA9894 全部 `QS_INDEX_OK` + `CALIBRATION_OK`（`re25=6626/7006/6892/7028`）+ `TB371FC_GROUP: all four unmuted`，用户亲耳确认系统扬声器已正常发声，且 Venus 硬解与息屏 USB 基线无回归。
