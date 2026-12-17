# test-088 · time_daemon 启动对照

直接重启已刷的 087 recovery `b6fd843349673953cef5c8f6becc45aa95c3fe5d78039f51ada5c489d606f7d5`，不重新刷写。沿用原 TF 载荷、`audit=0`、八核、停用启动动画及两项 RAM 目录权限修复。在 uptime 209.56 秒通过认证 ADB 暂停 `time_daemon`。此前捕获一次退出（状态 234），`init.svc.time_daemon` 从 `restarting` 变为 `stopped`，后续采样仍为 `stopped`。测试停用始终局限于本次诊断启动。

- `system_server` PID 2456 通过 Phase 500、550、600，`StartSystemUI` 返回。最后成功 ADB 采样为 uptime 243.38 秒，`sys.boot_completed` 尚为空。
- `time_daemon` 第四次退出没有再出现，其他不兼容原厂服务仍反复退出并触发 `sys.init.updatable_crashing=1`。内核日志最后看到 `qvrd_vndr` 第四次失败（246.874 秒）。这只能证明 `time_daemon` 的循环退出对复现并非必要，仍需独立判断其他崩溃和设备失联是否有关。
- 北京时间 03:50:10.212 枚举诊断 USB `0106`，03:51:23.165 消失，间隔 72.953 秒，03:51:41.306 重新枚举 R108。没有确认进入桌面。

[运行控制、框架和复位证据](../../evidence/los23/local-test-088-sd-stop-time-daemon/)
