# 相机、对焦和闪光灯

- 控制器：CAMSS/CCI、S5K4H7 后摄、HI1339、GT9772 对焦、LED flash。
- 来源：`docs/PORTING/68-2026-12-06-NATIVE-REAR-CAMERA-S5K4H7.md`、`docs/PORTING/69-2026-12-07-DUAL-CAMERA-AND-REAR-AF.md`、`docs/PORTING/70-2026-12-07-FLASH-LED-VIDEO-REC-AND-FLICKER-FIX.md`、`docs/PORTING/TB371FC-NATIVE-CAMERA-BRINGUP.md`。
- 依赖：CAMSS DTS、内核传感器驱动、原厂校准数据和 Camera HAL3 provider。校准与闭源资源不进入通用内核。
- 实机：传感器 ID、预览、后摄 AF、闪光灯视频录制和 flicker 检查。
- 跨 ROM：Camera provider、XML、SELinux 和校准文件放在目标 ROM 目录，通用层只提供内核和设备树接口。
- 状态：内核与部分 HAL 路径为 `PARTIAL`，第三方 ROM 尚无统一实机验收。
