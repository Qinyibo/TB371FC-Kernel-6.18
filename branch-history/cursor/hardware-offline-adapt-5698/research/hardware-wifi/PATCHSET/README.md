# Wi-Fi 候选补丁

| 文件 | 作用 | 状态 |
|---|---|---|
| `sm8250-lenovo-tb371fc-qca6390.dtsi` | 与 `patches/prototype/0003` 相同的板级描述 | 静态检查通过；ACK 真机待验收；6.18.64 扫描为历史真机 |
| `0001-arm64-dts-enable-qca6390-on-ack-kexec.patch` | 只在 kexec DTS 增加一行 include | 静态检查通过；编译通过：否 |
| `kexec-include.snippet` | 原文件上下文对不上时手工插入 | 未测试（它不是补丁） |
| `stub-labels.dtsi` `gpio-active.h` | 仅供 dtc，不是设备树 | 不进入内核树 |

dtbs_check、modpost、vermagic 需要 Codex 的 ACK 树 `/var/tmp/ack-61865-build`。本环境没有这棵树。
