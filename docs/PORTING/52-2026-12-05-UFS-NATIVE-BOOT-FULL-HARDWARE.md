# 52. TB371FC 普通 `boot_a` UFS 原生启动与全硬件修复合入实机验收

- **验证等级**：`DEVICE_VERIFIED`
- **测试日期与北京时间**：`2026-12-05 11:13 ~ 12:03 (UTC+8)`
- **匿名化设备标识**：`device01`（Lenovo TB371FC / SM8250，A 槽，`unlocked: yes`，`recovery_a` 已恢复同机原厂 TWRP `2fb51812...` 作为安全救援入口）
- **协作分支**：`collab/ack618-usb-bugfix`（基线提交 `991b4c1284b501ba75a5a1926f5f7f3f981e6d3a`）
- **上游参考基线**：`origin/exp/ack156-hardware-qualification`（`0e3820c`，采用上游普通 `boot_a` + 原厂 14 项 `dtbo_a` 替换索引 2 + `ufs-fbe.config` + 实体 UFS `super`/`userdata`/`metadata` 架构）
- **内核版本**：`Linux 6.18.65-tb371fc-android16-firststage+ #7 SMP PREEMPT aarch64`（压缩 `Image.gz`，SHA-256 `20e83378561ae0ed0306861216745408dd173146bd3247cd9c41dac09c87648e`）
- **实机验证产物哈希**：
  - `boot_a.img`（46,809,088 B，Android boot v2）：`050ef3658ebde3e78bfbc2ac3385340944005015a8d8667d8474df883145a595`
  - `dtbo_a.img`（4,299,963 B，14 项原厂表替换索引 2）：`45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
  - `vendor-ufs.raw`（501,952,512 B，EROFS lz4hc）：`29ffd09049fbff08b53fd1ae68d62331e39883acc9a2d15a80b58a027bf1c55c`
  - `vbmeta_disabled.img`（65,536 B，AVB0 `flags=3`）：`bd78efde32d4ed558ac6a287ed178ebefc51f8657c44a6a81a22665345543707`
- **脱敏实机验证日志**：[evidence/2026-12-05-ufs-native-full-verify.txt](../../evidence/2026-12-05-ufs-native-full-verify.txt)

---

## 一、架构总览与合入修复清单

本阶段完全脱离方案 A 的 USB NCM / 宿主 NBD 依赖，采用上游验证通过的 **原厂 R108 ABL 普通 `boot_a` 直接引导 ACK 6.18.65** 架构，将全套系统直接刷入机内物理 UFS，实现 **拔线独立冷启动、~50 秒直达 LineageOS 23 / Android 16 桌面、104 GiB 实体持久化软件 FBE `/data`**，并一次性同步合入了前期全部 6 大硬件修复：

1. **普通 `boot_a` + `dtbo_a` + `super` 原生启动链**：
   - `dtbo_a` 保留原厂 14 项 DT Table v0 结构（`id=0, rev=0`），原位替换索引 2 为 `tb371fc-r108-ordinary-boot.dtso`（`compatible = "lenovo,tb371fc", "qcom,sm8250"`，`qcom,board-id = <0x0b 0x00>`，`target = <&tb371fc_boot_chosen>`）；
   - `board-ufs.dtb` 导出 `/__symbols__/tb371fc_boot_chosen = "/chosen"`，并通过 `fdtoverlay` 离线合并验证；
   - `boot_a` 内核启用上游 `ufs-fbe.config` 全部 9 项配置（`F2FS_FS`, `F2FS_FS_SECURITY`, `BLK_INLINE_ENCRYPTION`, `BLK_INLINE_ENCRYPTION_FALLBACK`, `FS_ENCRYPTION`, `FS_ENCRYPTION_INLINE_CRYPT`, `DM_DEFAULT_KEY`, `QUOTA`, `QFMT_V2`），`cmdline` 启用 `lsm=...selinux...`；
   - 使用纯 Python 工具 [make_super_and_vbmeta.py](../../scripts/los23/host/make_super_and_vbmeta.py) 生成标准 `liblp` v10.0（`LP_TARGET_TYPE_LINEAR = 0`）+ Android Sparse `super.img`（`system_a` ext4 + `vendor_a` erofs）与 AVB0 禁用镜像 `vbmeta_disabled.img`，配合 16 MiB 空 ext4 `metadata.img` 一次刷入。
2. **完整同步全部 6 大硬件修复**：
   - **7.34 GiB 物理内存解锁**：普通 `boot_a` 实测 `MemTotal: 7,701,528 kB`（~7.34 GiB）；
   - **原生 120Hz + 60Hz 双模式显示 + 触控 + 背光**（补丁 `0007` + `nt36523_ts` + `tb371fc-ktz8866`）；
   - **三颗实体按键 + SPMI 野中断根治**（补丁 `0008` + `tb371fc-pm8150-keys.dtsi`）；
   - **PM8150B SMB5 充电 + ADC5 + Type-C 检测 + MM8013 电量计**；
   - **QCA6390 Wi-Fi (`ath11k_pci` + `michael_mic`)**；
   - **QCA6390 蓝牙全栈 + Android 16 Stable AIDL `btlinux` HAL**（补丁 `0009` + `vreg_l16a` + `btlinux_aidl_hal.c` + 全部 9 项内核内置固件 `CONFIG_EXTRA_FIRMWARE`）。

---

## 二、实机验收结果（`device01` 无线 root ADB 采集）

| 验收项目 | 实测原始证据 | 状态 |
| --- | --- | --- |
| 普通 `boot_a` 启动与桌面就绪 | `sys.boot_completed=1`，`ro.build.version.release=16 (sdk=36)`，`ro.boot.slot_suffix=_a`，`dtbo_idx=2` | PASS |
| 物理内存 | `MemTotal: 7,701,528 kB`（~7.34 GiB），`MemAvailable: 4,610,268 kB` | PASS |
| UFS 实体挂载与持久化加密 | `/`=`dm-0`(ext4 ro)、`/vendor`=`dm-1`(erofs ro)、`/metadata`=`sda11`(ext4 rw)、`/data`=`dm-46`(104G f2fs rw, `ro.crypto.state=encrypted`, `ro.crypto.type=file`)，跨刷写重启数据完整保留 | PASS |
| 120Hz/60Hz 显示、背光与触控 | `DSI-1 status=connected`，双模式 `2944x1840`，`backlight=97`，`NVTCapacitiveTouchScreen` | PASS |
| 三颗实体按键 | `pm8941_pwrkey`、`pm8941_resin`、`gpio-keys` 全部注册 | PASS |
| PM8150B 充电与 Type-C | `mm8013`、`pm8150b-usb`（`status=Charging, online=1, voltage=4.76V, current=94.5mA, ICL=1.5A`），`typec/port0: [device] / [sink] / normal` | PASS |
| QCA6390 Wi-Fi | `wlan0` `state UP`，实机联网并通过无线调试完成本次验收 | PASS |
| QCA6390 蓝牙 + `btlinux` HAL | `hci0` 就绪，`vendor.bluetooth-btlinux=running`，`IBluetoothHci/default` 已注册，开机自动 `enabled: true, state: ON`、`Bluetooth crashed 0 times` | PASS |
| 软安全 HAL | `IKeyMintDevice/default`、`IGatekeeper/default` 均在线 | PASS |
| 有线 USB Gadget 诊断 | 定位到主线内核 UDC 名称为 `a600000.usb`（非 4.19 原厂 `a600000.dwc3`），已实机验证 `g1/UDC=a600000.usb` 写入成功并同步修正至打包脚本，待下轮刷入冷启动复验 | PARTIAL |

---

## 三、复现脚本

- 云端打包脚本（含 `boot_a.img`、`dtbo_a.img`、`vendor-ufs.raw`，已更新 `a600000.usb`）：[scripts/los23/native/pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh)
- 本地 `super.img` + `vbmeta_disabled.img` 生成器：[scripts/los23/host/make_super_and_vbmeta.py](../../scripts/los23/host/make_super_and_vbmeta.py)
