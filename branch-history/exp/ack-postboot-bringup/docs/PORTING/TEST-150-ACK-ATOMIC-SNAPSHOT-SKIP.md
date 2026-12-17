# test-150 · 跳过显示快照的 atomic state

使用同一台 HA1W0JA3、同一张 TF 卡和 149 的 ACK 6.18.65。复用实际 149 recovery 解出的 DTB、第二阶段 initramfs 和 cmdline，逐项核对哈希。新 Image 只跳过 `msm_disp_capture_atomic_state()`，保留时间戳、双 DSI 和 KMS 寄存器采样。改动在 WSL 私有挂载空间编译，原始源码、Image 保留。`.config` 与 `Module.symvers` 逐字节相等，三份原模块的 vermagic 和导入 CRC 与新构建核对一致。保留原 ramdisk 内容以完成单变量对照。

boot v2 recovery 共 80,977,920 字节，本机路径 `D:/capture/test-150-ack-snapshot-atomic-skip-img/tb371fc-android16-firststage.img`，SHA-256 `2ed96068be47c184797a0a5a4efba94439c213d62f6e895e80f8e7a7593e294e`。只刷 `recovery_a`，核对产品、序列、A 槽、解锁状态及本机回退包。内核编译成功，modpost 报四个内核导出符号未生成版本号，三个实际载荷模块的导入 CRC 对照仍一致。

实机取得 SDK 5038 的认证 ADB，确认 `ro.adb.secure=1`。约 110 秒打开 RAM PDB 父路径，420 秒后设置背光节点权限。440.47 秒读到 `sys.boot_completed=1`，447.10 秒 ADB 仍响应，`system_server` 和 SurfaceFlinger PID 分别为 32653 与 7944。447.288 秒核对 `atomic-skipped` 与 `step=done`，紧接着内核采集结束。北京时间 13:32:27.387 诊断 USB 消失，13:32:31.294 同机重新枚举 Fastboot。尚未取得开机完成后的桌面截图。

atomic state 的加锁和复制对该次复位并非必要。`step=done` 记录在 devcoredump 之前，仍需区分快照余下流程、触发快照的 DPU 故障和同时发生的事件。下一轮在板级匹配的快照排队入口记录调用方并跳过排队。

[真机和镜像证据](../../evidence/los23/test-150-snapshot-atomic-skip/)
