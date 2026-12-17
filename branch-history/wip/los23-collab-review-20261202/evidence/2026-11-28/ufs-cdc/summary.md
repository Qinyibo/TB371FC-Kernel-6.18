# A 档实机 CDC 复测 · 2026-11-28

设备 `device01 / spinel / A 槽`。候选 `tb371fc-source-recovery.img` 为上轮同一 A 档，74,359,808 字节，SHA-256 `040d193fa3a5f26d1412adc5f387096c9f16f255b0cb357c084503cd671d6857`。仅写入 `recovery_a`，Fastboot 的发送和写入均为 `OKAY`。本轮候选保留在该分区，未执行回滚。

- +30.608 秒发送一次 R108 handoff 触发。+49.970 秒打开第二阶段串口，+50.635 秒确认设备身份并开始独立 60 秒观察窗口。
- +58.316 秒收到 `TB371FC-LINUX618-DIAG END`。从打开串口至完整报文相隔 8.346 秒。
- 诊断内核 `6.18.64-tb371fc-diag+`，boot ID `9248ebe8-0e56-49c8-a58c-0985135ad456`，CPU 0–7 在线，UFS 枚举 `sda` 至 `sdf`。
- 完整内核日志显示 `failover_init()` 返回 `0`，耗时 3 μs。相同镜像本轮完成报告传输。采集窗口和轮询间隔均有变化，前次截断的唯一原因尚未确定。
- 采集结束后主机仍看到第二阶段 CDC。本轮验收覆盖 Linux 诊断 initramfs、UFS 枚举和 CDC 完整传输。Android 启动未测。

原始串口 `final-cdc-acm.log`，独立第二阶段报告 `linux618-stage2-report.txt`，时间线 `final-timeline.txt`，设备与镜像核对见 `device-preflight.txt`。
