# 蓝牙故障树

| 层 | 判断 | 支持 | 反证 |
|---|---|---|---|
| 传输未知 | 原厂节点不在 UART 下 | fragment@81 目标是 vendor | 上游驱动仍可能内部打开某个 tty。没有 dmesg 就不能选 |
| 内核没有 hci0 | 桌面 DTB 很可能没放蓝牙节点 | ACK 成功文档只写显示/内存/触控 | 没人在 test-156 上读过 `/sys/class/bluetooth` |
| 固件 | QCA 蓝牙通常要 NVM/rampatch | 文档索引里有私有 `qca/` 文件，未随本分支提交 | 没有失败日志，不能说已经缺文件 |
| Android HAL | 设置打不开 | GSI 是 TrebleDroid | 只有 hci0 存在时这一层才成立 |
| 和 Wi-Fi 同一条 PCIe | 常见口头说法 | 芯片是组合芯片 QCA6390 | 原厂蓝牙节点没有 PCIe compatible。Wi-Fi 扫描日志没有 HCI |

## 假说

**H1**：桌面内核没有启用原厂这个平台节点，也没有启用任何 UART 蓝牙，所以没有 hci0。支持：成功镜像的变更记录里没有蓝牙。反证：缺 sysfs。

**H2**：hci0 其实在，Android 蓝牙服务没起来。必须由分类脚本证明 hci0=1 之后才成立。

不要把 `patches/peripherals/0002` 当成 H1 的修复。GPIO21 与原厂 reset 一致，这一点可以保留；`uart6` 和 PMU LDO 绑定没有本机日志。

## 成功 / 失败

成功：hci0 出现，`btmgmt info` 或等价只读命令能看到地址；再单独做扫描、配对、A2DP。开关、扫描、配对、耳机要分四次记录。BLE 和 HID 用同一只 hci0，不要另写驱动。

失败且没有 hci0：把分类文件和 dmesg 尾部带回来。不要 rfkill block，不要拉高 GPIO21 做试验，除非下一次任务明确只改这一只脚并保留回退。

共存：Wi-Fi 候选和蓝牙候选不要打进同一次 recovery。先让 Wi-Fi 扫描在 `mem=4608M` 上复现，再开蓝牙。
