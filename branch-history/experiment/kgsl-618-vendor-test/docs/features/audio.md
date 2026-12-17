# 音频和四扬声器

- 控制器：QDSP6 APR、WCD938x、四颗 TFA9894 QS 功放、板载 AMIC、USB Audio。
- 来源：`patches/tb371fc/audio-qs-sequential/`、`patches/tb371fc/audio-qs-group/`、`docs/PORTING/63-2026-12-06-FOUR-QS-SPEAKERS-COLDBOOT-VERIFIED.md`、`docs/PORTING/66-2026-12-06-ONBOARD-MIC-AND-USB-AUDIO.md`。
- 依赖：ADSP 固件、sound card DTS、TFA98xx firmware/calibration、tinyalsa/Audio HAL。
- 实机：QDSP6 APR 绑定、四声道顺序播放、板载录音和 USB Audio 枚举。完整扬声器测试按交接要求暂不重复。
- 跨 ROM：audio policy、mixer paths、VINTF 和 vendor audio HAL 必须按 ROM 单独维护。
- 状态：历史 Linux/LOS 路径 `PARTIAL`，QS 树外用户空间依赖仍需归档。
