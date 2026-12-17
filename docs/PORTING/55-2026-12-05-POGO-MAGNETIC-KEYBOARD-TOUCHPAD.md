# 55 · 联想原装磁吸键盘与多指触控板 (`17EF:6175`) 冷启动实机验收

- **日期**：2026-12-05 19:18–19:19 CST（UTC+8）
- **设备**：`device01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- **内核**：`6.18.65-tb371fc-android16-firststage+ #7 SMP PREEMPT Sat Dec 5 11:07:46 CST 2026 aarch64`（无需重新编译内核，直接复用主线 `i2c-hid.ko` / `i2c-hid-of.ko` / `hid-multitouch.ko`）
- **基线提交**：`10a439f0c3164e66bfc28f4f674ca6525c3d337b`（`collab/ack618-usb-bugfix`）
- **打包脚本**：[pack-ack618-ufs-cloud.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/scripts/los23/native/pack-ack618-ufs-cloud.sh)
- **脱敏原始证据**：[2026-12-05-pogo-keyboard-17ef-6175.txt](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/evidence/android/2026-12-05-pogo-keyboard-17ef-6175.txt)

---

## 一、实机验收结果汇总

| 验证项目 | 验证等级 | 关键实机证据 |
| --- | --- | --- |
| PM8150L 原厂常开供电轨（`vreg_l1c`/`vreg_l8c`/`vreg_l10c`） | `DEVICE_VERIFIED` | 三路供电均 `state=enabled`（`1.8V` / `1.8V` / `3.0V`），彻底消除 `i2c-13` 总线 SDA/SCL 0V 超时 |
| I2C-HID 磁吸键盘冷启动枚举 | `DEVICE_VERIFIED` | `13-0060` 绑定 `i2c_hid_of`，在 `3.079s -> 3.456s`（`0.377s`）枚举 HID 设备 `0018:17EF:6175.0001` |
| 三大 Linux 输入设备节点 | `DEVICE_VERIFIED` | `hid-over-i2c 17EF:6175 Touchpad` (`event4`)、`Keyboard` (`event5`, `kbd leds`)、`Consumer Control` (`event6`) 全部注册 |
| Android `InputReader` 原生接管 | `DEVICE_VERIFIED` | `dumpsys input` 确认三设备均为 `Enabled: true`，聚合 `Sources: KEYBOARD \| MOUSE \| TOUCHPAD`, `KeyboardType: 2` |

---

## 二、排查过程与关键根因修复

1. **硬件拓扑核对**：
   - 从原厂 `recovery_dtbo` `fragment@69` 及同机型实机记录确认：TB371FC 磁吸键盘桥接 MCU 挂接在 `qupv3_se13_i2c`（`i2c@a94000`，GPIO 36/37），地址 `0x60`，`clock-frequency = 1 MHz`，`hid-descr-addr = 0x01`，中断为 TLMM GPIO 110（`IRQ_TYPE_LEVEL_LOW`），复位引脚为 GPIO 114（`GPIO_ACTIVE_LOW`），唤醒引脚为 GPIO 108（`GPIO_ACTIVE_HIGH`），释放复位后需 `post-reset-deassert-delay-ms = 120`。
2. **根因 1（`fdtput -t u` 写 `0x60` 退化为 `0`）**：
   - 改为 `fdtput -p -t x ... reg 60` 后 `13-0060` 正常创建。
3. **根因 2（`i2c-13` 空地址超时与 `GPIO 36/37` 实测 `0 0`）**：
   - 对比测试 `i2c-11` 空地址 0.01s NACK vs `i2c-13` 空地址 1.04s 超时，并解绑驱动实测 `gpioget gpiochip1 36 37` 为 `0 0`，确认键盘 MCU 与 I2C 上拉缺少供电。
   - 反编译原厂基础 DTB 查出 3 路 `regulator-always-on` 供电轨：`pm8150a_l1`（`vreg_l1c`, 1.8V）、`pm8150a_l8`（`vreg_l8c`, 1.8V）、`pm8150a_l10`（`vreg_l10c`, 3.0–3.312V）。
4. **根因 3（`pm8150l` `fw_devlink` 循环依赖与子节点顺序）**：
   - `vdd-l1-l8-supply` 若指向 `regulators-0` 的 `vreg_s4a` 会与 `regulators-0 -> regulators-1 (vreg_bob)` 形成环路；且 `ldo10 (always-on)` 若写在同节点 `bob` 之前会触发自锁 `EPROBE_DEFER`。
   - 将 `vdd-l1-l8-supply` 指向 `vph_pwr` 并将 `ldo1`/`ldo8`/`ldo10` 放置在 `bob` 节点之后，冷启动一次通过并 0.38s 点亮全套磁吸键盘与多指触控板。

---

## 三、镜像哈希

- `boot_a.img`：`61,919,232` B，SHA-256 `c0663f0e39403fd1afe02bb362d2e000a2927fbe45011709cbdd09a110fb625f`（仅本地/云端保留，不进入 Git）。
