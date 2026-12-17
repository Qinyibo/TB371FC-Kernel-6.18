# TB371FC A17 指纹隔离实验

只适用于 2026-12-12 M1 测试机。仅供现场复测，禁止接入 init 或产品构建。
实验不改分区、功能声明、SELinux、软件 Gatekeeper 或既有截图修复。

## 启动链

- 物理 vendor 中的 `etc/permissions/android.hardware.fingerprint.xml` 令 SystemServer 启动指纹服务。HIDL manifest 是 `etc/vintf/manifest/android.hardware.biometrics.fingerprint@2.1-service.xml`。
- `etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc` 声明 disabled 的 `vendor.fps_hal` 和 `tb371fc_qseecomd`。两者可被显式启动。不要混淆另一个服务 `vendor.tb371fc_qseecomd`。
- `etc/init/init.tb371fc.fingerprint.rc` 调用 `bin/tb371fc_fp_early.sh` 和 `bin/tb371fc_fp_bringup.sh`。前者被 init 拒绝执行，后者检查就绪标记。
- 生效的启动镜像还含 `etc/tb371fc-boot-media/start.sh` 的 `fp_gatekeeper()`。这里直接启动了 `tb371fc_qseecomd`，并在 HMAC 初始化失败后仍启动 `vendor.fps_hal`。只检查物理 vendor 会漏掉这个入口。

## 还原和后续

实验只向 init 发送两次 ctl.stop。正常重启会恢复原有启动链，包括其已知缺陷。重启前重新核实 ADB、MM8013、电压和 USB 稳定性。
量产方案需同步处理指纹声明和实际启动入口，拆除强制写就绪属性的旧逻辑。先定位 QSEECom 进程退出与 HMAC 初始化失败的原因，确认真实注册、录入及解锁后再启用。禁止依靠延时启动或屏蔽日志。

## 现场操作及记录

操作前核实 adb devices、序列号、槽位、MM8013 的 capacity ≥ 5 和 voltage_now ≥ 3550000，每次操作前重新检查。USB 不稳定时退出。备份两个 init.svc 属性和启动链后，本轮依次向 init 发送以下请求。

```sh
setprop ctl.stop tb371fc_qseecomd
setprop ctl.stop vendor.fps_hal
```

- 物理 vendor 整分区备份 D:/capture/TB371FC-20261212-POWER-01/vendor-a-before.raw，SHA-256 为 6563af3d126a4e8bdb726412dfbf8cd3cab02ae03e06be41bd80a9855cc85a58。本次无需写回。
- uptime 108.666 秒出现 HIDL NoSuchElementException，启动前段 hwservicemanager 和 system_server 的 5 秒采样峰值为 83.79% 和 136.52%（单核为 100%）。第 125 秒 FP_HMAC_RC=134，指纹 HAL 首次启动 SIGSEGV，随后再次运行。配套进程 tb371fc_qseecomd 共记录 41 次 status 1 退出。高 CPU 在干预前也曾回落，不能据此归因全部耗电。
- uptime 332.21 至 462.24 秒，两进程 PID 不变。27 个采样区间内 hwservicemanager 平均 0.16%、峰值 0.4%，system_server 平均 0.34%、峰值 3.81%。内核和 Android 日志窗口内无指纹重试。两个被隔离服务保持 stopped。
- 原始日志保存在同一备份目录的 before/、stopped/。本目录 CSV 的 CPU 由 /proc/PID/stat 的 utime + stime 增量除以 CLK_TCK 和实际间隔计算。
