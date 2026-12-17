# test-085 · 无启动动画与 RAM 路径权限

使用 083 的同一 recovery、同一张 TF 卡和同一 Android 镜像。只写同机 `recovery_a`。通过已授权的 SDK ADB 5038 连接，`ro.adb.secure=1`、`uid=0`、Linux 6.18.64 均读回。213.50 秒设置 `debug.sf.nobootanimation=1` 并停止 `bootanim`。Android 在此前约 73 秒的 USB 窗口之后仍能响应 ADB，未捕获到 083/084 的 DPU encoder frame done timeout。这个对照改变了实际显示负载，不能判定 DPU 为硬复位来源。

## 两个可复现的启动错误与修复

1. `PhotonicModulator` 调用 AIDL Lights 返回 `-13`，原厂 HAL 具体报打开 `panel0-backlight/brightness` 时 `EACCES`。进程 UID/GID 为 1000，`brightness` 已是 `0664 root:system`，但绑定到 `/sys/class/backlight` 的 RAM `/data` 目录为 `0700 root:root`，阻止路径遍历。345.42 秒把该目录改为 `0755`，后续不再见这条 fatal，背光读回 102。下一次 `system_server` 走到 Phase 500 并因另一项检查退出。
2. PDB 日志报块路径打开失败，末端节点是同一诊断启动创建的 `/dev/block/loop54`，模式已经是 `0660 root:system`。它的两个临时父目录均为 0700。验证 backing file 位于 RAM `/data`，且 UFS `sd*` 全只读后，388.14 秒将两个虚拟目录改为 0711。PID 18189 随后通过 Phase 500（126 ms）、550（521 ms）和 600（70 ms），并完成 `StartSystemUI`（16 ms）。

## 最后结果

ADB 最后成功采样为内核 uptime 399.46 秒，`sys.boot_completed` 仍为空。最后内核日志约 401.349 秒。北京时间 03:20:02 诊断 USB 失联，03:20:20 枚举 R108。最后捕获的成功喂狗为 387.435 秒，中间仍有观测缺口。桌面待验证，`StartSystemUI` 只确认了启动调用返回。

主机辅助脚本 `los23-repair-082-runtime-dac.sh` 在现有的 082 诊断镜像上复用这两个只改 RAM 路径权限的操作，供自动化复测。[真机摘录及原始采集哈希](../../evidence/los23/local-test-085-stop-bootanim/)
