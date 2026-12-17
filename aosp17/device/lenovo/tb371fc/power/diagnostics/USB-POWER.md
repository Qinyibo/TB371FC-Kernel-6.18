# TB371FC A17 M1 供电实测，2026-12-12

本次未刷写任何分区。FP-ISOLATION.md 的两项临时隔离仍然生效。电量计模块在内存中更新，Health 访问的电源属性临时标为 sysfs_batteryinfo，重启后恢复原状。

## 数据边界

USB-quiet.csv 采用设备 uptime，每 5 秒一次，状态列来自真实 sysfs。NA 表示未导出，不能解释为数值零。电流单位 µA，按本机 charge_now 的增减判读，负值为充入。CPU 以单核计。
USB-quiet-exits.txt 是同一时间窗口由 init 报告的非零退出，不代表全部是崩溃。INIT-RESTARTS.tsv 来自另一次属性快照及链接器日志，unresolved 表示没有在对应记录确认缺库。

- 电脑 USB 口，Type-C sink/default，5 V。PM8150B 仅看到 pm8150b-usb-observed 在线。实机 pmic@2 只有 typec@1500 和 usb-vbus-regulator@1100 两个子节点，未看到 qcom,pm8150b-charger 或独立 pm8150b-usb 主充节点。SMB1396 已绑定，普通 USB 口下未启泵。TCPM current_max=0 不代表实际电池电流为零。
- 首轮 310.05 秒，63 点都在充电，但 healthd 在 uptime 1504.885 至 1506.902 秒记录短暂转放电。不能只看定时采样。
- 第二轮 1788.70 至 2098.73 秒，停止额外的实时诊断查询，仅保留固定采样。63 点均为 Charging，覆盖 1513.634 至 2103.209 秒的内核日志未发现这轮有充放电切换。平均净充入 334 mA，2381 至 2408 mAh，27% 保持不变。电压首末分钟中位数 3819 至 3821 mV，温度 19.7 至 19.6 摄氏度。静置结论不外推到使用中或原装充电器。
- 两轮亮屏均转为净放电，恢复熄屏后充入。Thermal Status 为 0，HAL Ready 为 false，无法据此排除所有温控问题。charge_type、input_suspend、charging_enabled 和 input_current_limit 均未导出。
- 310 秒内 22 个 init 服务累计非零退出 1384 次。vendor.usb-hal-1-2 单独退出 62 次，直接缺少 android.hardware.usb@1.0.so。不能推断这就是电池净放电的原因。未批量停服务或替换全局库。
- Health 未新增拒绝记录。system_suspend 读取独立的 wakeup4/name 有一条 permissive 审计。板级标签仅限定到测过的电源属性，避免将动态 wakeup 子节点归入电池类型。整机 enforcing 尚未验收。
- 回归通过 SystemUI 在省电设置页使用 KEYCODE_SYSRQ，MediaStore 新增 ID 67，1840×2944 PNG，115400 字节，is_pending=0，SHA-256 7905f808b50455140cd1a82a96c6bf27f352aa9f627d74ed39cbcb76ad01fb3e。

原始输出在 D:/capture/TB371FC-20261212-POWER-01 的 usb-idle、usb-quiet、cycles 和 screenshot.log。后续需用无线 ADB 对照原装充电器下的充电协商和亮灭屏净电流，期间不要改动温控或强制输入电流。
