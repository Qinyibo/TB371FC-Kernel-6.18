# TB371FC 实机只读采集 · #23 HDR 与原生音频

采集时间为 2026-12-20 22:24:31 至 22:24:46（电脑时间 UTC+08:00）。两条 ADB 连接指向同一台 TB371FC，采集固定使用 transport 8，权限为 shell。

共 17 个采集文件，合计 231,959 字节，不含本清单。四项 dumpsys、DRM 调试状态及 ALSA 节点均读取成功。4 份 XML 和 1 份 RC 已与设备端逐一核对 SHA-256，结果一致。

## 读取结果与未找到项

- 无权限拒绝或读取失败项。采集时 DSI-1 为 connected、disabled，DPMS 为 Off。EDID 成功读取 0 字节。PCM 播放节点 hw_params 返回 closed。
- **NOT_FOUND**　`/apex/com.android.hardware.graphics*`。已枚举 /apex 核实。`/vendor/lib64/hw/` 中有 gralloc.minigbm.so 和 mapper.minigbm.so，未找到文件名含 hwc3 的条目。
- **NOT_FOUND**　`/apex/com.android.hardware.audio/etc/` 和 `/apex/com.android.hardware.audio@1/etc/` 下均未找到 `audio_effects*.xml` 或 `audio_policy*.xml`。`/vendor/etc/` 递归匹配到 3 份，均已拉取。
- **NOT_FOUND**　`/vendor/etc/` 下未找到 .cnt 或 .patch。该目录的 init/init.tb371fc.audio.rc 包含 tfa98xx 模块和固件加载参数，已复制至 audio/tfa/。
- `/vendor/firmware/tfa98xx_QS.cnt` 为 26,245 字节，位于指定复制范围 /vendor/etc/ 之外，仅列入文件清单。音频清单按完整路径递归匹配 tfa、nxp、speaker、audio，忽略大小写，共 14 项。

## A · #23 HDR 显示状态

| 本地相对路径 | 字节 | 设备来源或采集命令 |
|---|---:|---|
| `hdr/dumpsys-display.txt` | 35736 | `adb shell dumpsys display` |
| `hdr/dumpsys-sf.txt` | 74117 | `adb shell dumpsys SurfaceFlinger` |
| `hdr/card0-DSI-1.txt` | 858 | `/sys/class/drm/card0-DSI-1/ (ls -la, status, enabled, modes, dpms, connector_id, uevent, edid)` |
| `hdr/dri0-state.txt` | 5258 | `/sys/kernel/debug/dri/0/state` |
| `hdr/graphics-ls-la.txt` | 485 | `/vendor/lib64/hw/ (ls -la), /apex/com.android.hardware.graphics*` |

## B · 原生音频

| 本地相对路径 | 字节 | 设备来源或采集命令 |
|---|---:|---|
| `audio/mixer_paths_tb371fc.xml` | 716 | `/vendor/etc/mixer_paths_tb371fc.xml` |
| `audio/audio_effects_config.xml` | 10790 | `/vendor/etc/audio_effects_config.xml` |
| `audio/audio_policy_configuration.xml` | 673 | `/vendor/etc/audio_policy_configuration.xml` |
| `audio/audio_policy_volumes.xml` | 13582 | `/vendor/etc/audio_policy_volumes.xml` |
| `audio/asound-cards.txt` | 96 | `/proc/asound/cards` |
| `audio/asound-pcm.txt` | 79 | `/proc/asound/pcm` |
| `audio/pcm0p-hw_params.txt` | 8 | `/proc/asound/card0/pcm0p/sub0/hw_params` |
| `audio/pcm0p-info.txt` | 169 | `/proc/asound/card0/pcm0p/info` |
| `audio/firmware-etc-ls-la.txt` | 1372 | `/vendor/firmware/, /vendor/etc/ (ls -la)` |
| `audio/dumpsys-audio-flinger.txt` | 46219 | `adb shell dumpsys media.audio_flinger` |
| `audio/dumpsys-audio-policy.txt` | 41430 | `adb shell dumpsys media.audio_policy` |
| `audio/tfa/init.tb371fc.audio.rc` | 371 | `/vendor/etc/init/init.tb371fc.audio.rc` |
