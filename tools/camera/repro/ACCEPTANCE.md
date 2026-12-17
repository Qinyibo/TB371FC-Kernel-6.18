# 真机验收卡（需机主授权；下列采集命令为只读）

1. 首先记下待测 boot、DTBO、vendor、HAL SHA 和同一次开机标识。保留当前已验证的启动/四扬/充电基线，不自动重启或刷写。通过 `adb -s SERIAL shell dumpsys media.camera`、`adb -s SERIAL shell uname -r`、`adb -s SERIAL shell cat /proc/sys/kernel/random/boot_id` 确认环境。报告里不公开设备序列号、局域网地址或 boot ID 原值。
2. 枚举必须两个实体 ID：0 S5K4H7 / rear、1 HI1339 / front；按 sensor/endpoint 验 RAW 连续帧。只枚举 1 个、假图或测试图都不算通过。
3. 系统 Aperture：每颗连续 15 秒预览、切换三轮，分别拍照并从共享存储打开 JPEG；每颗录像至少 30 秒，打开实际文件检查分辨率、时长、连续画面及麦克风音轨。不要把编码器列表或标称 30fps 记成实测。在一次冷启动内再做休眠唤醒、回前后台和相机重开。
4. 独立 Camera2：经批准安装各自的诊断包并仅给相机权限，启动 com.tb371fc.rawcalprobe/.Probe。用 `adb -s SERIAL logcat -d` 过滤 `JPEG_PASS|ENCODE_PASS|PROBE_END|ERROR|Fatal signal`。前后各须两次 open、有效 JPEG、每路 40 个单调时间戳 AVC 帧、zero capture errors；旧基线只验证软件 AVC。再用另一实际第三方应用测预览、录像和返回前台，不能用一个探针泛化给所有 App。
5. AF：后摄在明亮、固定、纹理清晰的近/中/远目标上交替点击，各十次；同时记锁焦 P50/P95、成功率、维持清晰/寻焦、录制中变焦点表现；校色卡可另作焦点和色彩对照。前摄不冒报自动对焦。历史同目标重复约 595–596ms，换目标一次 2.089s，一次拒锁；无光不硬扫，不能说已达“快又准”。如果出现供电告警、重启、CCI 错误、焦点电机异常，停止而不是循环重试。
6. 归档本次结果（仅计数、哈希和脱敏摘要）：`Aperture front/rear`、`Camera2 front/rear`、`AF`、`存储重启保留`、`四扬/充电` 分开报 pass/fail/not-tested。新组合只看到注册或 `CAMERA_RESULT=0`，尤其只注册一颗时，不继承 RAM 版双摄证据。

仓内证据：[前摄](../hi1339-rawcal/verification.md) · [后摄](../s5k4h7-rawcal/verification-live.txt) · [AF](../rear-focus/LIVE-NOTES.md)。历史含后摄颜色 HAL 的实测为 RAM 覆盖；相同镜像重复冷启动、长录像、多光源色卡和任意第三方稳定性尚未据此验收。
