# test-151 · 跳过显示故障快照排队

以 149 的 ACK 6.18.65 为基线。保留同一张 TF 卡、DTB、第二阶段 initramfs、启动参数和三份载荷模块，正常加载背光。唯一内核差异是在 TB371FC 上记录显示快照调用方并在 `kthread_queue_work()` 前返回。构建后 `.config` 和 `Module.symvers` 一致，三份载荷模块的 vermagic 与符号 CRC 通过比较。只写同机 HA1W0JA3 的 `recovery_a`。

Recovery 为 80,977,920 字节，SHA-256 `c5711aad6a8abfd3512d5f10b2b75c4af11c812c5c9ad0562080e0ec0ee0ad91`，本机在 `D:/capture/test-151-ack-snapshot-queue-skip-img/tb371fc-android16-firststage.img`。

认证 ADB 首次在 441.30 秒取得 `sys.boot_completed=1`，444.60 秒仍响应。446.088 和 446.104 秒分别记录两次双 DSI 命令触发；该记录没有命令字。446.185 秒记录 `queue-skipped caller=dpu_encoder_underrun_callback`，之后没有更新的 kmsg。北京时间 13:46:18.599 诊断 USB 消失，13:46:22.646 同机回到 Fastboot。最后捕获的成功喂狗是 441.122 秒。未确认桌面。

完整显示快照未进入工作队列，复位仍出现。欠载中断和它之前的显示状态转换需要继续定位。复位后 PMIC 的 `Hard Reset` 和 `PS_HOLD` 不能单独证明复位发起者。

[真机、补丁和镜像证据](../../evidence/los23/test-151-snapshot-queue-skip/)
