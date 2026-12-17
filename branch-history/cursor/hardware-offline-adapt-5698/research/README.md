# 硬件离线研究

分支从成功基线拉出，见 `BASELINE.md`。总顺序和风险在仓库根目录的 `HARDWARE-HANDOFF.md`。

| 目录 | 内容 |
|---|---|
| `hardware-wifi/` | QCA6390。6.18.64 已扫描。ACK 桌面待分类 |
| `hardware-bluetooth/` | 原厂节点不在 UART 上。没有启用补丁 |
| `hardware-audio/` | DTBO 是 WSA881x + WCD938x，和 TFA9894 候选冲突 |
| `hardware-suspend/` | 一次只删一个诊断 cmdline |
| `hardware-120hz/` | test-123 的 60Hz VFP 仍在成功链上。优先双模式补丁 B |
| `hardware-memory/` | 只审计。不恢复全部内存 |

每个目录有 `VERIFY.sh`。主机上可以全部跑，不需要设备。
