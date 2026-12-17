# test-083 · 延迟 Android 交接

082 已在同机复现 60–77 秒的 Android USB 失联窗口。083 只替换第二阶段 initramfs 的 `/init`，在完成 SD 镜像核验和加载显示模块之后延迟 Android init 交接 120 秒，每隔 10 秒记录设备 uptime。回读逐项比对 45 个 initramfs 成员，只有 `/init` 改变。Image、DTB、cmdline、image-list 与 082 执行镜像一致。

80,601,088 字节的 boot v2 recovery SHA-256 为 `b49d2af689b99e20f63cf6d0d85e96d9d0e7cce9f6ffa4a538a1d9ff52671ac1`。执行端位于 `outputs/tb371fc-linux618-android16/local-test-083-sd-handoff-delay/`。核对原 TWRP 回退镜像、同机 HA1W0JA3、spinel、A 槽及解锁状态后，仅写入 `recovery_a`。TF 卡留在平板里，system 和 vendor 通过只读挂载与样本校验，data 解压至 RAM 并验证完整哈希。

- Linux 在 72.48 秒开始等待，192.49 秒交接给 Android。等待满 120 秒，未复位。Android 自动配置的 apply 和 verify 均为 7/7。
- 北京时间 02:57:20.370 观察到 USB PID `0106`，22 次 ADB shell 采样成功。内核 uptime 243.12 秒时，`activity`、`window`、`media.audio_flinger`、`media.audio_policy` 均已注册。`sys.boot_completed` 一直为空。该主机上的 ADB shell 已实测，密钥授权流程待单独验证。
- 最后一次捕获到的成功喂狗为内核 236.666 秒，最后捕获的 kmsg 在 244.821 秒，是 DPU encoder frame done timeout。同一窗口还见原厂 XR 服务因 seccomp 过滤器解析失败退出，以及原厂 `qdgralloc` 报 handle 不兼容。三者均需进一步交叉核对，当前没有证据把任一项定为复位源。
- 02:58:33.401 观察到 PID `0106` 消失，距该接口出现 73.031 秒。02:58:51.370 出现 R108，之后同机回到 Fastboot。故障仍在进入 Android 后复现。失联前存在日志盲区，不能用已捕获的最后一次喂狗计算实际咬狗时间。

[真机日志摘要及原始日志哈希](../../evidence/los23/local-test-083-sd-handoff-delay/)
