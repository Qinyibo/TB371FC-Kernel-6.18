# 音频和四扬声器

- 控制器：QDSP6 APR、WCD938x、四颗 TFA9894 QS 功放、板载 AMIC、USB Audio。
- 来源：`patches/tb371fc/audio-qs-sequential/`、`patches/tb371fc/audio-qs-group/`、`docs/PORTING/63-2026-12-06-FOUR-QS-SPEAKERS-COLDBOOT-VERIFIED.md`、`docs/PORTING/66-2026-12-06-ONBOARD-MIC-AND-USB-AUDIO.md`。
- 依赖：ADSP 固件、sound card DTS、TFA98xx firmware/calibration、tinyalsa/Audio HAL。
- 实机：QDSP6 APR 绑定、四声道顺序播放、板载录音和 USB Audio 枚举。完整扬声器测试按交接要求暂不重复。
- 跨 ROM：audio policy、mixer paths、VINTF 和 vendor audio HAL 必须按 ROM 单独维护。
- 状态：历史 Linux/LOS 路径 `PARTIAL`，QS 固件、音频 HAL、tinyalsa ABI 与匹配模块已纳入 v2。v2 用户确认外放正常，但通用 TFA 驱动缺少历史分组门控。v3 恢复匹配实机的受保护模块，参见[资源清单](../resources/README.md)。

LOS v3 四 QS 外放 `DEVICE_VERIFIED`。暂停重播两轮均四颗校准检查通过、整组开声，用户听音正常。录音与 USB Audio 不在本次听音结论内。
