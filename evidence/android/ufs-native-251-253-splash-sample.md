# 251–253 · ACK 早期读取开机画面校准

2026-12-05 00:05–00:13，北京时间。<DEVICE-SERIAL>，A 槽。三轮均从 recovery_a 由原厂 ABL 直接启动 ACK，使用机内 UFS system/vendor 和临时 RAM 数据卷。普通 boot_a 本轮保留原始版本。

| 轮次 | 镜像 SHA-256 | 变量与结果 |
| --- | --- | --- |
| 251 | a569933e99437d0860daa46fb8e94cf647f54e7527621368c9ff2e69673d988d | 250 内核增加一次性采样。DTB/ramdisk/cmdline 回读一致。配置和重链接内核导出符号 CRC 均核对。Android 正常启动，CDC 初段和 50.59 秒 ADB 未取到采样日志。 |
| 252 | abd54410b65a36eb20d43086e90aed8edcfb94e8735fd2f67bd7ccde286492ce | 同一内核，向 boot 头命令行末尾追加 log_buf_len=4M。镜像解包显示主字段末端是 log_buf_，扩展字段开头是 len=4M。实际 /proc/cmdline 只出现 log_buf_。扩展字段在同机本轮 recovery 路径未传进内核，改动未生效。 |
| 253 | 31fa62365c2a4169588364cc3d06d7cb86f53c2007137fb84bdf0150f28b1836 | 同一内核、DTB、ramdisk，把主字段里的 raid=noautodetect 换成 log_buf_len=4M。MD 为模块，诊断 initramfs 不载入。内核命令行和 ADB 均读到完整日志参数，采样通过。 |

各镜像均为 26,849,280 字节。251–253 的同一内核 Image 为 bcae3867256e4e648f29e1994c88e1ce32d0b2fa9d0f9cb2809bf9aafe65352a。251 源码交付作业为 96e209872b10da63e803fadd2540c829，Codex 审核后补加根 compatible 校验。

253 在内核 0.004104 秒确认了 no-map 区，映射 0x9c8a0000..0x9d4a9fff（第 768–1839 行，避开与转储共址的前 8 MiB）。0.006088 秒的 8192 个样本中，296 个像素去除 alpha 后非黑，也均与首个样本不同。亮度缩略图保留中部成块图案。结果证实这条 recovery 启动路径中，早期 ACK 可以从已验证的物理窗口读到结构化像素。物理屏是否仍在扫描此区、普通启动是否会到采样代码仍待独立验证。

253 在 51.70 秒经认证 ADB 读到 sys.boot_completed=1。现场确认可见 Android 界面，触摸无反应。输入快照只列三颗实体键，未见 Novatek 触摸设备。采样、显示和输入取证后，主机按脚本主动请求回 Fastboot，再恢复 TWRP。ADB 请求与随后返回顺序均有时间记录。

三轮依次只写 recovery_a，最终原 TWRP 回读一致。boot_a SHA-256 为 123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626，recovery_a 为 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7。原始镜像和日志位于 D:/capture/test-251-ack-splash-read/、D:/capture/test-252-ack-splash-log/ 和 D:/capture/test-253-ack-splash-log-primary/。253 的 splash-first-adb.txt SHA-256 为 d4755643bbaf35069b7bd40acd50b3f66f5eadd7747e975593f89e322872675f。
