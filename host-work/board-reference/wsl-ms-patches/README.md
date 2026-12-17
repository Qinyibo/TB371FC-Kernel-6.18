# WSL `/root/ms` 未推送内核补丁与配置快照

本目录导出自宿主 WSL `/root/ms/src`（分支 `opt/official-adapt-ksu-20261121`，基于 4.19 R108 基线）及 `/root/ms/out-*/.config`，仅作只读参考档案保存。

## 文件说明

- `0001-tb371fc-memory-monitor-and-nandswap-compat.patch`（commit `37303f0c5`）：为 4.19 内核补充 `/proc/memory_monitor` 与 `/proc/nandswap`（配合 `ZRAM_WRITEBACK`）兼容接口。
- `0002-wip-kernelsu-and-ps5169-usb-qmp.patch` + `ps5169.c`：
  - 新增 Parade **PS5169** USB 3.1 / DisplayPort Type-C linear redriver 驱动（`drivers/usb/misc/ps5169.c`），以及在 `drivers/usb/phy/phy-msm-ssusb-qmp.c` 根据 `get_redriver_exist()` 调整 QMP PHY 参数的草稿；**移植 Linux 6.18 Type-C USB3/DP 时可直接对照 PS5169 寄存器初始化序列与极性切换逻辑**；
  - `drivers/kernelsu/Kconfig` 局部未提交调整。
- `configs/{out-base,out-ksu,out}.config`：对应构建输出配置快照。
