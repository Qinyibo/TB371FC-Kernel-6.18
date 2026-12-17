# 板级驱动缺口与定向逆向清单（TB371FC · 2026-09-21 本轮产出）

口径说明（全部实测，不按名字猜）：
- 器件是否存在 = 设备自身 `dtbo.img` 反编译出的 compatible 节点（`analysis/R3F_DTBO_HARDWARE_INVENTORY.txt`，13 个 overlay 全量 `dtc`）。
- 驱动是否存在于源码 = `git grep <commit>` 只查提交内容，不查工作区（避免我早先自己拷进去的文件污染，见 PROJECT_STATE §36.10）。
- 原厂内核是否真的带它 = 原厂 Image 明文字符串与配置内嵌 IKCONFIG 双向核对（`analysis/R3D_D2_BUILD.txt`、`R3G_SYMBOL_SOURCE_COVERAGE.txt`）。

三棵树：**官方镜像** = `/root/gpl-tb371fc`（社区镜像，非原厂原始包）；**候选** = `/root/ref-kernel`（smith-dog @ `90d6eb97`）；**tem423** = `/root/tb371fc-kernel`（4.19.315）。

| # | 器件（DT 兼容串，实测） | 原厂配置符号 | 官方镜像 | 候选树 | tem423 | 原厂 Image 里的证据 | 结论 |
|---|---|---|---|---|---|---|---|
| 1 | `ktz,ktz8866a` / `ktz,KTZ8866b` 背光×2 | `BACKLIGHT_KTZ8866A/B=y` | 无 | **有**（387/333 行，真实现） | 有 | `ktz8866a`、`ktz8866b`、`ktz,KTZ8866b` 字符串 | 可从候选树取用 |
| 2 | `mitsumi,mm8013c06` 电量计 | `MM8013C06_BATTERY=y` | 无 | **有**（901 行） | 有 | `mm8013_probe start!` 等 24 条 | 可从候选树取用 |
| 3 | 触摸（Novatek NT36532；面板 BOE/TIANMA 3K DSC） | `TOUCHSCREEN_NT36532=y` | 无（只有 `nt36xxx` 另一符号） | **有**（3600 行 + 4 文件） | 有 | `match nt36532_dsi_vdo_boe_drv`、`[Vendor]:BOE, [TP-IC]:NT36532` | 可从候选树取用 |
| 4 | `goodix,fingerprint`×2 | `INPUT_FINGERPRINT=y` | **有** `drivers/input/fingerprint/gf_spi.c` | 有 | 有 | 目录+符号存在 | 只是符号名不同，不是缺失 |
| 5 | `nxp,ctn730` NFC/笔 | `NFC_CTN730=y` | **有** `drivers/misc/ctn730/`（符号叫 `NFC_NXP_CTN730`） | 有 | 有 | 128 条字符串 | 符号名不同，不是缺失 |
| 6 | `onnn,redriver`×10 | （无同名符号） | **有** `ssusb-redriver-nb7vpq904m.c` | — | — | — | 官方树另有同型号驱动，可用 |
| 7 | `qcom,smb1390-charger-psy`×10 | `SPINEL_CHARGER=y`（同名符号无源） | **有** `smb1390-charger-psy.c` | 有 | 有 | `spinel` 字符串实为键盘 HID 与面板名，**不能当作充电器驱动证据** | 充电实体是 smb1390；`SPINEL_CHARGER` 是什么仍待证 |
| 8 | `isentek,OCH8801-0` 霍尔 | `SENSOR_DHALL_OCH8801=y` | **无** | 无 | 无 | 无 `och8801` 字符串 | **真缺**：见逆向目标 A |
| 9 | `hq_redriver,ps5169` | `USB_REDRIVER_PS5169=y` | **无** | 无 | 无 | `Dps5169_`、`Dps5169_DP_FLIP` 等 11 条 | **真缺**：见逆向目标 B |
| 10 | ~~`Lenovo,simtray-status`~~ **本机 DT 里没有这个节点**（13 个 overlay 全文查无；该串只出现在原厂 Image 的 of_match 表里） | `SIMTRAY_STATUS=y` | **无** | 无 | 无 | `simtray_probe`、`simtray-status` | **修正**：这条不是"缺驱动"，而是别的 SKU/变体用的节点；本机不需要 ⇒ 从逆向清单移除 |

**净结论**：原先"15 项缺失"里有 4 项是符号改名造成的误判（#4/5/6/7），#10 是"驱动有表、本机无节点"；
真正需要新代码的只剩 **#8 霍尔 OCH8801、#9 PS5169 redriver**，外加低优先的 `DEBUG_BOOTLOADER_LOG`/`SERIAL_NUM`；
#1/2/3/11 可由本地已有源码取用——这也是 D2 的来源依据。

## 已用证据解决的疑问（不再当假设）
- **`SPINEL_CHARGER` 不是充电器驱动**：原厂 Image 里 `spinel` 只出现在三处——构建路径 `/home/<HOSTUSER>/jenkins_build/spinelu_mp_user/...`、
  面板名 `mdss_dsi_panel_spinel_{boe,tianma}_nt36532_dsc_3k_video`、以及 `Lenovo Keyboard Pack for Spinel` HID 键盘。
  本机充电 DT 节点是 10 个 `qcom,smb1390-charger-psy`（原厂 Image 内也有 `SMB1390` 串），官方镜像树里就有该驱动。
  ⇒ "充电驱动缺失"这一条撤销；`spinel` 是**平台/面板代号**，别再当器件名。
- **PS5169 是 extcon 消费者**：节点 `reg = <0x28>`（I2C 0x28）、`extcon = <&…>`，原厂串含
  `failed to get extcon for redriver`、`redriver_i2c_probe`、`redriver_set_{USB,DP,USB_AND_DP}_mode`、
  `Dps5169_{DP,USB,USB_AND_DP}{,_FLIP}` ⇒ 行为是"按插拔/朝向事件切换 TX/RX 极性"，不是充电或枚举的必要前提；
  逆向它之前要先用 D2 起系统看 USB 是否已经能用（`onnn,redriver` 官方驱动在位时）。
- **OCH8801 霍尔节点细节**：`dhall@18`（I2C 0x18）、`data-range=<0>`、`hall,bias_support=<0>`、`hall,bias-ratio=<0x5a>`、
  `hall,irq-gpio=<… 0x9e …>`；原厂串 `och_hall`、`och_hall_status`。
  另外注意：NT36532 触摸驱动自己还有 `nvt_hall_check_wq/nvt_hall_check_func`，键盘 HID 有 `kb_hall_value` ⇒ 本机"霍尔"有三处不同来源，
  **不要把其中任意一个的存在当成另一个已满足**（这正是 §36.11 那类误判的来源）。

| 11 | HQ sysfs（模块侧 `hq_register_hw_info` 的唯一真缺提供者，§25） | `HQ_SYSFS_SUPPORT=y` | 无 | 无 | **有** `drivers/misc/hqsysfs/`（511 行） | — | 可从 tem423 取用 |
| 12 | `DEBUG_BOOTLOADER_LOG`、`SERIAL_NUM` | =y | 无 | 无 | 无 | `bootloader_log`（1 条）、`serial_num`（9 条） | 真缺但低优先（观测/序列号，不影响启动主链） |

**净结论**：原先"15 项缺失"里有 4 项是符号改名造成的误判（#4/5/6/7），真正需要新代码的是 **#8 霍尔、#9 PS5169、#10 SIMTRAY、#12 两项**；#1/2/3/11 可由本地已有源码补齐——这也是 D2 的来源依据。

## 互锁关系（本轮链接错误实测，别当风格问题）
候选树里这三个符号是**编译期互锁**，不是可有可无：

```
gf_spi.c:324 ─┐
              ├─ 读 hall_disable_fp_pk  ← 定义在 drivers/input/hall_sensor.c:36
qpnp-power-on.c:988 ─┘                         │
                                               ├─ 调 cd_next        ┐
                                               └─ 调 goodix_tp_reset ┴← 都在 Goodix 触摸栈里
smb5-lib.c:7642/7645 ─ 调 usb_is_plugin ← Goodix 触摸栈 EXPORT_SYMBOL
```
含义：在这些树里"霍尔↔指纹↔电源键↔充电"的联动是绑在 Goodix 触摸栈上的。原厂（`spinelu`）内核的 Image 里
**没有** `usb_is_plugin`/`hall_disable_fp_pk` 这两个符号名 ⇒ 出厂源码用的是另一套（OCH8801 驱动自己提供联动），
所以：
- 编不出来时**不要**注释调用或塞占位实现（那是把别家互锁改成静默失效）；
- 正确做法是要么整套启用树内 Goodix 栈（D2 采用，且在无对应 DT 节点时不探测、只作符号提供者，已登记为偏差），
  要么按目标 A 逆向出 OCH8801 驱动、由它提供同样的联动语义。

## 定向逆向目标（一次一个，均须能改变下一步决策）
**A. `isentek,OCH8801-0` 霍尔驱动**（最高优先：它决定皮套唤醒，且在原厂形态下是指纹/电源键联动的提供者）
- 输入证据：DT 节点（`analysis/R3F_DTBO_HARDWARE_INVENTORY.txt`）、原厂 Image 中相关函数/字符串、`hall_disable_fp_pk` 语义（合盖禁用指纹与电源键长按）。
- 输出要求：I2C 地址与寄存器初始化序列、中断/GPIO 配置、状态机（开盖/合盖判定与去抖）、它导出的联动接口。
- 验证方法：先只做"读状态+打印"，与原厂在同一 GPIO 上的 `gpioget`/中断计数比对；再验证合盖时原厂与我们的行为差异（显示、指纹可用性与霍尔状态的因果必须实测，不能推测）。

**B. `hq_redriver,ps5169` USB redriver**（关系到 Type-C 高速切换；注意本机 DT 里 `onnn,redriver` 节点有 10 个而 ps5169 只有 2 个，别假设二者等价或互斥）
- 输出要求：寄存器初始化序列、翻转（DP/DN flip）判定与 `usb_is_plugin`/orientation 的联动。
- 验证方法：以 D2 起系统后的 `dmesg`、`/sys/bus/i2c/devices` 与原厂对照，先看原厂节点是否被绑定（原厂驱动在内建，我们缺位时节点应当"无驱动"）；只有确认 USB 枚举受它影响才继续投入。

**C. `Lenovo,simtray-status`**（低风险：疑似 GPIO 上报；先用 DT 的 GPIO 号与原厂 `simtray_probe` 字符串定位即可判断是否 30 行级别的小驱动）

**D. `SPINEL_CHARGER` 到底是不是独立驱动**：`spinel` 一词在本机 DT/原厂 Image 中是**平台与面板代号**（`mdss_dsi_panel_spinel_*`），而充电 IC 的 DT 是 `qcom,smb1390-charger-psy`。要么它是 smb1390 的 Lenovo 改名变体，要么真有一个独立充电模块。判据：原厂 Image 中 `spinel` 邻域字符串与 `smb1390` 符号是否同段；不做这个判定前，不要写任何"充电器缺失"的结论。

## 尚未证实但已登记的外部线索（只算声明）
- `tem423` 树带现代 `fs/erofs`（18 文件/7149 行）与 `arch/arm64/configs/vendor/tb371fc_defconfig`（含 `CONFIG_EROFS_FS=y+ZIP+XATTR+ACL+SECURITY`，且保留 `MODULE_SIG*` 自签）——与我们 §20 的移植**清单逐字同构**。
- 该项目自述 ColorOS 15 / ZUI 16 可用、A16 卡在 eBPF（外部另有 `fuck-bpf` 项目声称让 <4.19 设备启动 Android 16 QPR2）。**均未在本机验证**；下一步要用真实 A16 镜像的实际失败项来判断，而不是照搬。
