# TB371FC 6.18 启动日志交接 · 2026-11-25

工作分支为 `collab/twrp-pstore-readback`，基于 `exp/native-display-6.18@9ae8564`。本轮处理的是 **4.19 TWRP 读端**。6.18 的第一次真机日志仍待取得，R108 到 6.18 的交接停点仍未知。

## 已确认的结果

| 对照 | 实测 |
| --- | --- |
| 原版 TWRP 3.7.1_12-0 | 4.19.157 #1 关闭 PSTORE 和 DEVMEM，运行时 FDT 没有 ramoops。工具报告 `no_previous_log_interface`。 |
| Reader v1 | #789 注册了 `0x27e000000` 的 2 MiB ramoops。写入唯一 kmsg 标记后正常重启，第二次启动挂载了 pstore，目录为空。PMIC 报告 cold boot。该候选的 TWRP UI 自动挂载了 /data。 |
| 无界面 warm 变体 | 禁用了 TWRP UI 自启动，实机检查未挂载 /data 或 /metadata。运行时 FDT 包含 warm reset 属性，写入 kmsg 的标记在本次 dmesg 可见。重启后 USB 短暂枚举了 recovery，采集中断。后来可读的 recovery 报告 warm boot、pstore 为空。无法将这个空目录归属到紧接标记写入的第一次启动。 |

两份候选刷入后的镜像区段读回 SHA256 均与输入一致。当天收工前，已把原 `recovery_a` 刷回并从原 TWRP 复核整分区哈希为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。随后已发出正常重启命令。

## 构建与复核

- 构建工具为 `scripts/build-twrp-ramoops-reader.py`。输入是本机保存的原版 TWRP 镜像与 #789 的未压缩 Image，需 dtc v1.7.2 的 `fdtput` 和 `fdtget`。使用 `--headless-warm` 构建无界面 warm 变体。
- 回读工具为 `scripts/read-twrp-pstore.py`，用 `--marker` 校验本轮唯一标记。主机测试入口为 `python3 scripts/test-read-twrp-pstore.py`。
- Reader v1 SHA256 为 `60c748614b37c5514eeed757069a69739fee736a2dbabcac57d0d546cfe68f2a`。无界面 warm 变体为 `d0ede812d4579aea533404f52c91232f7855fadbd38fc1853ab47df4166196b5`。
- 本地 `artifacts/2026-11-25/inputs/` 保存构建输入、完整 recovery 回退读回及其 SHA256。`artifacts/2026-11-25/runs/` 保存两轮镜像、原始日志和恢复记录，均由 Git 忽略。

## 下次从这里开始

1. 在无界面 recovery 启动时把 boot ID、PMIC 复位原因、挂载表与 pstore 原始数据收集到 tmpfs。主机在 ADB 枚举后一次拉取，并绑定尝试编号。用一次新候选验证首次重启能否取到完整证据。
2. 若采集完整且 pstore 仍为空，核实写入是否到达 console ring，再区分复位保留和读端问题。需要更早的可观测性时，转硬件 UART 或经过验证的内存交接。
3. 读端验收后，才把匹配的 ramoops 布局接入 R108 和 6.18。核对两端保留内存、kexec 段和日志布局。原方案记录的 `0x9e380000` 位于 TWRP 的显示保留区内。
4. 实机以 Fastboot 核对 `spinel`、本机序列号和目标槽位。保留已核验的 C17 恢复路径与本机原 recovery 备份。诊断期间保留用户数据与加密元数据，每日收工再恢复本轮改动的启动分区。

相关分支背景见 [6.18 开放 HAL 方案](13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md) 与 [R108 kexec 真机记录](../../evidence/build/2026-11-21-tb371fc-r108-kexec-handoff.md)。
