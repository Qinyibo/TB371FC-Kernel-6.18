# 2026-11-28 A 档云端 QEMU 结果

云端根目录 `/hy-tmp/tb371fc-migration`，QEMU 11.1.3，源码 `efa5fff5a8d596cac0fe84f648cefeea25ae2f73`。复用 `runs/recovery-package-20261128/output/payload` 对应的 A 档二级载荷，来源哈希见 `input.sha256`。真机 A 档 carrier SHA-256 为 `040d193fa3a5f26d1412adc5f387096c9f16f255b0cb357c084503cd671d6857`。

- `board/` 使用 A 档 DTB 的模拟副本，附 `/timer` 适配及参考模型参数。6.18 在 4.543 秒进入诊断 initramfs。22 秒窗口内未收到串口报告结束标记，部分板级设备仍在等待供应方探测。
- `generated-no-stdin/` 使用 QEMU 生成 DTB，Image 和 initramfs 保持相同。普通串口输出 6.18.64、八核在线和 `TB371FC-LINUX618-DIAG END`，14 秒观察期内未见 panic。超时用于收束 QEMU 进程，完整报告在超时前已收到。
- 初次 `generated/` 也收到结束标记，但 Bash 脚本输入混进了 QEMU 串口，触发按字符串搜索的 panic 误报。隔离标准输入的结果为本轮依据。

此结果覆盖 6.18 用户空间和诊断报告生成。真机 USB CDC 完整传输留待同一 A 档镜像复验。
