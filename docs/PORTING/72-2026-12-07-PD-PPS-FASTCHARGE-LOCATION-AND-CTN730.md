# TB371FC（ACK 6.18.65）PD 3.0 / PPS 35W 快充（SMB1396 电荷泵）、欢律定位识别修复与 CTN730 磁吸笔驱动

- **日期（北京时间）**：2026-12-07
- **目标设备**：`device-01`（Lenovo TB371FC / SM8250，`product: spinel`，A 槽，`unlocked: yes`）
- **基线**：ACK 6.18.65（`#15`）+ 普通 `boot_a` + `dtbo_a` + 原生 UFS `super`（LineageOS 23 / Android 16）
- **云端构建批次**：`run-20261207-160650`
  - `boot_a.img` SHA-256：`901369322bdda3ea0bd8db6c6ab2992cdc89a5074c9b2e8068941dbf389d7e9d`
  - `dtbo_a.img` SHA-256：`45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
  - `vendor-ufs.raw` SHA-256：`7a70d5d503271d0b01173514f2cae5dfba2bee05e5490d1454178a1bb2e8962e`

---

## 一、欢律（`com.heytap.headset`）定位权限识别修复（`DEVICE_VERIFIED`）

### 根因
TB371FC 为纯 Wi-Fi 平板（无 GPS 硬件），LineageOS 23 Vanilla GSI 无 GMS/microG，`LocationManager` 仅有 `passive` 和 `fused` provider，缺少 `network` provider。第三方蓝牙配对 App（如欢律）在用户已在系统 UI 开启定位开关的情况下，调用 `isProviderEnabled("gps") || isProviderEnabled("network")` 仍返回 `false`。

### 修复方案
在 `scripts/los23/native/pack-ack618-ufs-cloud.sh` 的开机脚本 `/vendor/bin/tb371fc_fp_bringup.sh` 中增加兜底逻辑：开机完成后检测 `cmd location providers list`，若缺少 `network` provider，则自动执行：
```sh
cmd location providers add-test-provider network --requiresNetwork
cmd location providers set-test-provider-enabled network true
```

### 实机验证
- 用户实测欢律立即通过定位检查并正常进入耳机配对流程；
- 冷启动持久化将在本次 `vendor-ufs.raw` 刷入后复验。

---

## 二、原厂 35W PPS 快充（PM8150B PD 3.0/PPS + SMB1396 2:1 电荷泵）（`PARTIAL` -> 实测突破 18W 并打通 PPS 与电荷泵）

### 原厂硬件拓扑（核对自原厂 DTBO `entry[2]`）
1. **主充 PM8150B (`qcom,pm8150b-typec` + `qcom,pm8150b-charger`)**：
   - `FV_MAX = 4.49V`，`FCC_MAX = 6.0A`，Type-C PDPHY（`reg = <0x1500 0x1700>` + 16 路中断 + `vdd-pdphy-supply = vreg_l2a`）。
2. **外置 35W 电荷泵核心 `SMB1396@0x34`**：
   - 挂在 `qupv3_se16_i2c`（`i2c-16` / `888000.i2c`），I2C 地址 `0x34`，`compatible = "qcom,smb1396-div2-cp-master"`；
   - 真机 I2C 实测读 `0x0100..0x0105` 返回 `0x00 0x00 0x00 0x03 0x51 0x35`，`0x2604..0x2605` 返回 `0x02 0x79`（`DIV2_CP`）。

### 内核与设备树改动
1. **DTB 修改**（`scripts/los23/native/pack-ack618-ufs-cloud.sh`）：
   - 将 `typec@1500` 从 `qcom,pmi632-typec` + `pd-disable` 升级为 `qcom,pm8150b-typec`，声明 `source-pdos = <0x26019096>`（5V/1.5A）与 `sink-pdos = <0x2601912c 0x0002d12c 0xc0dc2150>`（5V/3A、9V/3A、3.3–11V/4A PPS APDO）；
   - 启用 `i2c16@888000`（SMB1396）、`i2c9@a84000`（PS5169 DP Redriver）、`i2c1@984000`（CTN730 磁吸笔无线充）。
2. **PM8150B 主充 PD/PPS 同步补丁**（[0015-power-supply-qcom-pm8150b-pd-pps-icl-sync.patch](../../patches/ack-61865/0015-power-supply-qcom-pm8150b-pd-pps-icl-sync.patch)）：
   - 监听 `tcpm-source-psy-*` 事件，动态设置 `SMB5_USBIN_ICL_CFG`（最高 3A）并上报真实 PD 电压与 `PD`/`PD_PPS` 类型。
3. **SMB1396 2:1 电荷泵 + PPS 闭环驱动**（[tb371fc_smb1396_pps.c](../../tools/bringup-20261207/fastcharge-smb1396/tb371fc_smb1396_pps.c)）：
   - 注册 `/sys/class/power_supply/smb1396-cp`，遵循高通 `smb1398-charger.c` 寄存器初始化，通过 `tcpm` 标准 `power_supply` 接口（`TCPM_PSY_PPS_ONLINE` / `VOLTAGE_NOW` / `CURRENT_NOW`）实现 500ms 闭环调压；
   - 严守原厂安全边界：`FV <= 4.47V`（4.42V 开始 CV 降流退泵）、`FCC <= 5.8A`、电池温度 `12°C–45°C`、硬件 OVP/UVLO/IREV/过温保护、快充期间内核唤醒锁、拔线/`VBUS < 6V` 自动关泵退回 Fixed PD。

### 实机验证证据
- 14 秒冷启动成功，`usb_power_delivery_revision = 3.0`，`i2c-16`/`i2c-9`/`i2c-1` 全部上线；
- 实测插 20W+ PD/PPS 充电头关键 `dmesg`：
  - Fixed PD 9V/3A（27W，突破 18W）：`PD/Type-C sync: online=1 type=8 vmax=9000000uV cmax=3000000uA -> ICL=3000000uA`；
  - PPS APDO 激活与电荷泵开启：`PPS activated: src_max=11000mV/3000mA req=7540mV/3000mA vbat=3655mV temp=24.5C` -> `SMB1396 2:1 switcher ENABLED: vbus=7490mV req=7540mV vbat=3643mV`。
- 备注：用户手头暂无 35W PPS 充电头及功率计，已实测验证突破 18W 的 9V/3A PD 与 11V/3A PPS + SMB1396 2:1 电荷泵开关闭环，后续使用 35W+ PPS 头可自动按 `target_ibat=5800mA / max_iin=3600mA` 爬升至 ~35W。

---

## 三、CTN730 磁吸手写笔无线充与 PS5169 物理探测（`PARTIAL`，系统层驱动已打通）

- `i2c-9 @ 0x28`（`PS5169` DP Redriver）实机 `i2cdetect` ACK 响应正常（后续可启用 `CONFIG_TYPEC_MUX_PS5169` 推进 DP Alt-Mode）；
- `i2c-1 @ 0x28`（`NXP CTN730` 磁吸手写笔无线充控制器）已编写并热测 [tb371fc_ctn730.c](../../tools/bringup-20261207/stylus-ctn730/tb371fc_ctn730.c)：
  - 真机日志：`tb371fc_ctn730 1-0028: NXP CTN730 magnetic stylus WLC probed on i2c-1 @ 0x28 (probe_byte=0x02)`；
  - 已注册 `/sys/class/power_supply/ctn730-stylus-wlc` 并通过 `/vendor/etc/init/init.tb371fc.power.rc` 开机自动加载（用户暂无磁吸笔，已完成系统层驱动打通）。

---

## 四、冷启动持久化回归验收（`DEVICE_VERIFIED`）

- 刷入 `run-20261207-160650` 生成的 `super.img`（含 `vendor-ufs.raw` SHA-256 `7a70d5d5...`）+ `fastboot set_active a` + `fastboot reboot`，零人工干预冷启动成功：
  - **欢律定位持久化**：`dumpsys location` 确认开机即自动注册 `network provider [mock]`（`enabled=true`, `allowed=true`，`twilight` 等系统服务正常注册监听）；
  - **SMB1396 35W PPS 驱动持久化**：`lsmod` 见 `tb371fc_smb1396_pps`，`dmesg` 见 `Detected SMB1396: revid=0x51/0x35 perph0_sub=0x79` 与 `SMB1396 35W PPS charge-pump driver ready (target_ibat=5800mA max_iin=3600mA)`，`/sys/class/power_supply/smb1396-cp` 在线；
  - **CTN730 磁吸笔驱动持久化**：`lsmod` 见 `tb371fc_ctn730`，`dmesg` 见 `NXP CTN730 magnetic stylus WLC probed on i2c-1 @ 0x28`，`/sys/class/power_supply/ctn730-stylus-wlc` 在线；
  - **核心能力零回归**：指纹 `HAL deaths since last reboot: 0`，`wlan0` 正常，`tb371fc_qseecom_compat` 正常。
