# test-086 · 单核对照

083 recovery 载荷只追加 `maxcpus=1`，继续使用同一 TF 卡。Image、DTB、initramfs、镜像清单及原有 120 秒交接延时一致。80,601,088 字节 boot v2 recovery SHA-256 为 `2b2efb424c3e0dbef81ed3842b71d4765b46352a4eec71c3e4b8114bd80c873b`。执行端在 `outputs/tb371fc-linux618-android16/local-test-086-sd-single-cpu/`。验证设备身份和回退镜像后仅写 `recovery_a`。

- 189.65 秒交接 Android，230.02 秒通过授权 ADB 读回在线 CPU 仅为 `0`。停止启动动画。首次通过 ADB 标准输入送脚本超时，改成单次 shell 命令并使用内建 `read` 检查 UFS 只读，284.27 秒确认两项诊断 RAM 目录权限修复均生效。
- PackageManager 初次启动用时 89.6 秒。PID 2717 完成 Phase 500、550、600，Phase 600 中的 StatsCompanion 回调也成功返回。最后一次成功采样为 uptime 559.13 秒，`sys.boot_completed` 仍为空。
- 完整采集窗口结束后，平板失去 ADB 并重新枚举 R108。现有记录未覆盖从 Phase 600 到复位的全部设备侧输出。单核不足以消除故障。暂缺桌面与复位根因证据。

[镜像校验、权限读回与启动摘要](../../evidence/los23/local-test-086-sd-single-cpu/)
