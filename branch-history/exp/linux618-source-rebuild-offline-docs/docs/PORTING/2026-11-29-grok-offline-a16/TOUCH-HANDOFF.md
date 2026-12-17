> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# Android 触控交接 · NVTCapacitiveTouchScreen

审计依据仅来自指定文档与同机被它们指向的小文件。横屏、竖屏、四角与滑动验收由 Codex 或现场人员完成，**本轮不声称已经通过**。Android InputReader / 唤醒后触控仍待在 LOS23 图形栈稳定后验证（见 PORTING 31）。

## 证据索引

| 文件 | 主机路径 |
| --- | --- |
| 端口说明 | `C:\Users\Administrator\Documents\Codex\2026-11-28\new-chat-4\work\TB371FC-continue\docs\PORTING\31-2026-11-28-TIANMA-VISUAL-TOUCH.md` |
| evdev 采样 | `...\TB371FC-continue\evidence\tianma\2026-11-28-evdev-events.json`（96 条） |
| 触控状态 | `...\outputs\tb371fc-m2-touch\run-visual-touch\touch-status.log` |
| 同轮摘录 | `...\TB371FC-continue\evidence\tianma\2026-11-28-visual-touch.txt`（PORTING 31 指向） |
| 同轮 dmesg | `...\outputs\tb371fc-m2-touch\run-visual-touch\dmesg.log`（状态日志指向的同次启动） |
| 驱动补丁 | `...\TB371FC-continue\patches\touch\0001-input-tb371fc-port-hardened-novatek-spi-to-linux618.patch` |
| 主机记录 | `...\outputs\tb371fc-m2-touch\run-visual-touch-host.log` |

这次触控采集发生在 2026-11-28 的 Linux 诊断镜像上，不是 072/073 的 Android 16 启动。072/073 指定日志里没有 InputReader 或 evdev 打开记录。

## 真实输入设备

- **evdev 名称**：`NVTCapacitiveTouchScreen`。dmesg.log 第 1742 行：`input: NVTCapacitiveTouchScreen as /devices/virtual/input/input0`。驱动宏 `NVT_TS_NAME`（补丁约第 1968、1513 行）与之一致。
- **节点**：`touch-status.log` 第 1 行 `Novatek input ready: event0 bus=SPI dev=13:64`。dmesg.log 第 1743 行探针成功路径为 `spi14.0`。两处编号记录并存，不以其中一边改写另一边。
- **Vendor / Product**：补丁在注册时只设置 `ts->input_dev->id.bustype = BUS_SPI`（约第 1515 行），**没有**给 `id.vendor` / `id.product` 赋值。因此不能写 `Vendor_XXXX_Product_YYYY.idc`，也不应使用全 0 的 VID/PID 文件名。
- **笔设备**：`nvt_parse_dt` 记录 `novatek,pen-support=0`（dmesg.log 第 1725 行），本轮只有触屏设备，没有 `NVTCapacitivePen`。

## INPUT_PROP_DIRECT、ABS 与多点

- **INPUT_PROP_DIRECT 已在驱动中设置**：补丁约第 1461 行 `ts->input_dev->propbit[0] = BIT(INPUT_PROP_DIRECT);`。指定的 `touch-status.log` 没有单独转储 `EVIOCGPROP`，但与同次 dmesg / 补丁交叉后，应视为已置位。
- **ABS 能力**：`touch-status.log` 第 2 行 `ABS capabilities: 661800000000000`，按位为 `ABS_MT_SLOT`(47)、`ABS_MT_TOUCH_MAJOR`(48)、`ABS_MT_POSITION_X`(53)、`ABS_MT_POSITION_Y`(54)、`ABS_MT_TRACKING_ID`(57)、`ABS_MT_PRESSURE`(58)。这是 Type B 多点协议。
- **ABS 范围（内核侧，非 ioctl 转储）**：
  - 默认 `TOUCH_DEFAULT_MAX_WIDTH 1840`、`TOUCH_DEFAULT_MAX_HEIGHT 2944`（补丁约第 1972–1973 行）。dmesg.log 第 1733 行在固件加载前打印了这组默认值。
  - `novatek,super-resolution=10`（dmesg.log 第 1728 行）。注册时 `input_set_abs_params(..., 0, ts->abs_x_max * ts->super_resolution, ...)`（补丁约第 1495–1498 行）。
  - 固件更新成功后 `nvt_get_fw_info` 会用固件字节覆盖 `abs_x_max` / `abs_y_max`（补丁约第 702–703、736 行），但 dmesg 只打印了 `fw_ver=0x1A, x_num=60, y_num=40`（第 1740 行），**没有**打印覆盖后的 ABS 上限。因此 **0–18400 / 0–29440 只是「默认值 × 10」的推论，不是已抓到的 EVIOCGABS**。
- **实采事件**（`2026-11-28-evdev-events.json`，与 PORTING 31、visual-touch.txt 第 20 行一致）：96 个 evdev 事件，3 次接触（tracking id 0/1/2）、2 次离开。代码为 `EV_ABS` 53/54/48/58/57、`BTN_TOUCH`(1,330)、`SYN_REPORT`。原始 X=9189–9989，原始 Y=1469–26970。这些点落在 0–18400 × 0–29440 内，但 **不能代替 ioctl 的 min/max**，也不能代替四角校准。
- 面板模式是 `2944x1840@120Hz`（PORTING 31；visual-touch.txt 第 17 行）。驱动默认触控轴是 1840 × 2944（再乘 super-resolution）。**轴向是否与横屏 framebuffer 对齐，现有证据不足以下结论**，必须靠现场四角/滑动，而不是现在写一条猜测性的轴交换配置。

## Android 16 InputReader 是否需要 `.idc`

AOSP 将带 `ABS_MT_POSITION_X/Y` 且置了 `INPUT_PROP_DIRECT` 的设备分类为 `touchScreen`，不强制提供 `.idc`。安装位置通常是 `/vendor/usr/idc/`（以及 `/system/usr/idc/`、`/odm/usr/idc/`、`/product/usr/idc/`）。命名规则：

- 优先用 evdev 名称，非字母数字字符替换为 `_`。对本设备即为 `NVTCapacitiveTouchScreen.idc`。
- 或者 `Vendor_XXXX_Product_YYYY.idc`（十六进制）。本驱动未设置 VID/PID，这条路径不可用。

**本轮判断：分类与基本映射不需要先放一份 `.idc`。** 理由：

1. 驱动已设置 `INPUT_PROP_DIRECT`，并注册 Type B 槽位、`BTN_TOUCH` 和 MT 坐标。
2. 名称已明确，但 VID/PID 缺失，不能写 Vendor/Product 文件。
3. 标准 AOSP `.idc` 没有得到本证据支持的「交换 X/Y」属性；用一份没有 ioctl 范围、也未经四角验收的配置去改轴向，属于推测，故 **不写配置草案**。

若 Codex 现场发现 Android 把该设备当成 touchpad、内屏关联错误，或四角映射颠倒，再补最小文件：

```text
# 仅在分类失败或 orientationAware 需要显式打开时考虑
# 安装路径：/vendor/usr/idc/NVTCapacitiveTouchScreen.idc
device.internal = 1
touch.deviceType = touchScreen
touch.orientationAware = 1
```

在那之前不要提交这份文件。轴向如果不对，应优先用 `EVIOCGABS` 对照 2944×1840 显示，考虑在驱动里修正 ABS，而不是先写一份无依据的 `.idc`。

## 建议 Codex 在图形栈稳定后做的验收（本轮未做）

1. `cat /proc/bus/input/devices` 与 `EVIOCGABS` / `EVIOCGPROP`，确认名称、`INPUT_PROP_DIRECT`、以及固件覆盖后的 X/Y min-max。
2. 横屏、竖屏、四角点按与滑动，由现场人员看光标是否落在手指处。
3. 不要把诊断镜像上的 evdev 采样当成 Android InputReader 已通过。

**本报告结论：不要为 072/073 的下一轮刷入预置 `.idc`；先让 InputReader 直接认 `NVTCapacitiveTouchScreen`，用四角验收决定要不要再补配置或改驱动轴向。**
