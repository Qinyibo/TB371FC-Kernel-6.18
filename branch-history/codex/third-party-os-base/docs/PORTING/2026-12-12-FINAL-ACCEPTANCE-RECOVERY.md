# 2026-12-12 最终实机验收恢复记录

> 历史轮次。指纹、Venus、QS 与 Codec2 的资源缺口已在 v2 补齐。下文状态仅适用于原轮次，最新证据见 [LOS v2](../validation/2026-12-12-los-v2.md)。

状态：`PARTIAL`

本轮使用矩池云全新环境构建的候选包进行 A 槽刷写。设备型号核对为 `product: spinel`，当前槽位为 `_a`，`unlocked: yes`，`recovery_a` 未操作，`userdata` 未清除。

候选包的 SHA-256：

- `boot_a.img` `d216aa2d4847adba5ad5d88e1723ee1e7911e703bd09ef526cad7f4876e1c08e`
- `dtbo_a.img` `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
- `super.img` `5a4acc943ea24f2ef77376c8879a5e72089e7fde91ca6a491ed40781e16963d0`

刷写结果：`boot_a` 和 `dtbo_a` 写入成功，`super` 写入成功。刷写后设备黑屏反复重启，未进入 Android。随后使用已知可启动的历史 `boot_a` `9f2bb0a85477be1ff90a890af91b7de49f77fdaf90d002b42e140c87eb890579`、`dtbo_a` `4ed6d1f2c283b796063cf452828b321520953d1a415a7b56a1b474fbb5e3a35c` 对应的历史 DTBO，以及 `artifacts/2026-12-07/pps-stop/super.img` 回退。恢复后 Android 正常上线。

恢复后的自动化证据位于 `artifacts/2026-12-12/final-acceptance-device01-recovery-evidence/`。设备重新启动一次并在约 42 秒后重新上线，运行内核为 `6.18.65-tb371fc-android16-firststage+ #15`。

已观察到的运行态事实：

- 指纹、`tb371fc_qseecom_compat`、`sg`、`tb371fc_goodix_fp` 已加载。
- `s5k4h7`、`hi1339_raw`、`tb371fc_gt9772`、CAMSS 已加载。
- `venus_core`、`venus_dec` 已加载。
- `snd_soc_tfa98xx`、`tb371fc_firstcard_listen` 已加载。扬声器听感未测试，按用户要求记为 `NOT_TESTED_USER_UNAVAILABLE`。
- Android Camera HAL 枚举到 2 个设备。仅完成枚举，未完成拍照、自动对焦、录像和闪光灯的实机操作验收。
- 日志扫描未发现 kernel panic、Oops、RCU stall、hung task、UFS I/O error 或 Venus fatal error。

未通过或未完成：

- 新候选包启动失败，不能作为冻结基准。
- 完整 Venus 固件 `venus.mdt` 尚未从云端资源恢复，因此不能宣称完整硬件视频解码通过。
- QS 音频树外资源缺失情况尚未形成可独立复现的完整构建输入。
- Wi-Fi、蓝牙、显示刷新率、GPU、UFS 性能、触控/手写笔、DP、OTG、microSD、PD/PPS、深度休眠和长稳测试尚未在本轮重新完成。

