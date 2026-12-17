# 传感器、霍尔和自动旋转

- 控制器：SLPI、BMI3x0、TCS3408、QMC630x、BU52053NVX 以及 41 项传感器。
- 来源：`patches/sensors/0001-hexagonrpcd-map-full-persist-sensors-registry-dir.patch`、`patches/sensors/0002-hexagonrpcd-support-fast-rw-persist-registry.patch`、`docs/PORTING/54-2026-12-05-SLPI-SENSORS-FULL-STACK.md`、`docs/PORTING/57-2026-12-05-AUTOROTATE-41-SENSORS-AND-AP500U-STYLUS-VERIFIED.md`。
- 依赖：SLPI firmware、PAS/QRTR、主线 FastRPC `hexagonrpcd`、sensor HAL 和 persist registry。
- 实机：冷启动 41/41 枚举、自动旋转、霍尔 lid 状态和温度读取。禁止在运行中强杀 `hexagonrpcd`。
- 跨 ROM：sensor service、权限和 rotation policy 在目标 ROM 层，registry 路径保持 ABI 兼容。
- 状态：`DEVICE_VERIFIED`。
