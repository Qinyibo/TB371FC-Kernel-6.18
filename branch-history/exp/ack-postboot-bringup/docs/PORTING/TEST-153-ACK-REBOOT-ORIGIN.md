# test-153 · 找到开机后回 Fastboot 的发起者

沿用 test-151 的 TF 卡和板级载荷，保持快照排队跳过，在 DSI 短命令发送前仅追加命令类型、命令字和进程名。真机 80,977,920 字节 boot v2 recovery 的 SHA-256 是 `e83566aaa1c665a055acdddf948cd399fb0ab2641b41213081c540cef2582e28`，本机位于 `D:/capture/test-153-ack-dsi-command-trace-img/`。只写同机 `recovery_a`。

- 437.976 秒，Android init 记录 `TB371FC_NATIVE_SYS_BOOT_COMPLETED=1`。440.62 秒 ADB 读取 `sys.boot_completed=1` 并随后截图。
- 445.071 秒，PID 156 `tb371fc-reboot` 发送第一条双 DSI DCS `0x28`（关显示），445.093 秒发送第二条 `0x10`（进入睡眠）。445.188 秒 DPU 报欠载，快照没有排队。北京时间 15:12:16.857 USB 断开，15:12:20.795 同机 Fastboot 枚举。
- 启动前段 187.326 秒，DRM Composer 进程也曾发送 `0x28` 与 `0x10`，接着成功发出 `0x11` 和 `0x29` 唤醒面板。在这一启动中，同样的两条 DCS 命令曾正常执行。

定位到第二阶段 `tb371fc-android-guard`。它收到开机完成标记，就把回退倒计时缩短到 `seconds() + 8`，到期通过 `fexecve()` 启动 `tb371fc-reboot`。标记到第一次关屏约 7.10 秒，与整数秒时基一致。153 中的 DPU 欠载发生在诊断程序主动发起关屏后。早期内存硬锁死另有实机证据，继续保留 `mem=4608M` 对照。

下一轮保留失败回退和总超时，只从回退条件移除开机完成标记，复测同一欢迎页、Launcher 和认证 ADB 的持续性。

[真机与封装证据](../../evidence/los23/test-153-dsi-command-trace/)
