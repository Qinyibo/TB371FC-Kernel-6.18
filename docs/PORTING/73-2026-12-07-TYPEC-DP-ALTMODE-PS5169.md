# TB371FC（ACK 6.18.65）Type-C DP Alt-Mode 外接显示驱动打通（PS5169 + QMP Combo PHY + MDSS DP）

- **日期（北京时间）**：2026-12-07
- **目标设备**：`device-01`（Lenovo TB371FC / SM8250，`product: spinel`，A 槽，`unlocked: yes`）
- **云端构建批次**：`run-20261207-163559`
- **镜像校验**：`boot_a.img` SHA-256 `c49c0dc20a118f9f108b112167f9e34c7c7962116901609c72bc2dd67376ae16`
- **验证级别**：`PARTIAL`（内核 DRM/Type-C/Redriver/PHY 全链路冷启动实机绑定验证通过；尚待外接 Type-C 转 DP/HDMI 显示器进行终端投屏实测）

---

## 一、硬件拓扑与内核改动

1. **硬件探测实证**：
   - `i2c-9 @ 0x28`（`a84000.i2c`）：实测读取 `0xAC..0xAF` 返回 `0x87 0x69 0x0a 0x00`，确认为 **Parade PS5169 Rev A0** DP Redriver（TB371FC 主板无 `FSA4480`，DP AUX / 高速切换全部由 `PS5169` 负责）。
2. **内核补丁与模块**（[0016-usb-typec-ps5169-optional-reset-gpio.patch](../../patches/ack-61865/0016-usb-typec-ps5169-optional-reset-gpio.patch)）：
   - 启用 `CONFIG_TYPEC_MUX_PS5169=m` 增量编译带完整 `MODVERSIONS` CRC 的 `ps5169.ko`，并将 `reset-gpios` 改为 `devm_gpiod_get_optional()`（匹配原厂 DTBO 无独立 reset GPIO、上电即处于非复位态的设计）；
   - 将 `aux-bridge.ko`、`aux-hpd-bridge.ko`、`phy-qcom-qmp-combo.ko`、`typec_displayport.ko`、`ps5169.ko` 集成进 `boot_a` ramdisk（`scripts/los23/native/pack-ack618-ufs-cloud.sh`）。
3. **DTB 全链路 OF Graph 串通**（`ENABLE_DP_ALTMODE=1`）：
   - 补齐 `vreg_l18a`（`0.912–0.920V`）供 `usb_1_qmpphy` PLL 供电；
   - 串联 `PM8150B typec@1500/connector`（`altmodes/displayport`: `svid=0xff01`, `vdo=0x00001c46`）↔ `ps5169@28`（`orientation-switch` + `retimer-switch`）↔ `usb_1_qmpphy@88e8000`（`mode-switch` + `orientation-switch`）↔ `mdss_dp@ae90000`（`data-lanes = <0 1 2 3>`）；
   - `usb@a600000` 保持 `maximum-speed = "high-speed"`（USB2 HS-PHY），与 DP 通道零冲突。

---

## 二、真机冷启动验收证据

- **DRM 连接器上线**：`/sys/class/drm/card0-DP-1` 成功注册；`dmesg` 确认 `msm_dpu ae01000.display-controller: bound ae90000.displayport-controller (ops msm_dp_display_comp_ops)`。
- **PS5169 + QMP + Aux Bridge 绑定成功**：
  - `dmesg`：`ps5169 9-0028: Found PS5169 with chip revision 0x000a`；
  - `lsmod`：`ps5169 (ref=3)`、`phy_qcom_qmp_combo (ref=3)`、`aux_bridge (ref=2: ps5169,phy_qcom_qmp_combo)`、`aux_hpd_bridge (ref=1: qcom_pmic_tcpm)`、`typec_displayport`；
  - `devlink`：`/sys/class/typec/port0/supplier:i2c:9-0028` 已绑定。
- **Type-C DP Alt-Mode 注册成功**：
  - `/sys/class/typec/port0/port0.0/active=yes`
  - `/sys/class/typec/port0/port0.0/svid=ff01`
  - `/sys/class/typec/port0/port0.0/vdo=0x00001c46`
- **零回归**：有线 USB ADB、`card0-DSI-1` 主屏、`tb371fc_smb1396_pps`、`tb371fc_ctn730` 全部正常。
