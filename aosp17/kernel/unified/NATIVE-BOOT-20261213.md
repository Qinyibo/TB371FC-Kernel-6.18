# TB371FC 原生 Vendor 启动记录

本次以 RC9 system、统一 ACK 6.18.65、4 KiB 内核页和 Android 17 userdebug 验证。通过 Bootloader 的正常重启路径从 UFS 进入 Launcher3，没有在启动时写入 ADB 属性。此次未验证断电冷启或 enforcing。

| 实机回读 | 有效字节 | SHA-256 |
| --- | ---: | --- |
| boot_a | 40525824 | `311eaf3deb97f5fdd153db1e722ceaa49603e8d40858c255cbf1649fea5f36f8` |
| vendor_a | 102862848 | `b5ba52fdeaa57a2e2a31641e090831710594a2b89c4c30cb2c3d47d65bbe9663` |

## 实机证据

```text
3.805 I init: Copied ramdisk prop to /second_stage_resources/system/etc/ramdisk/build.prop
boot_progress_system_run: 10080
boot_progress_ams_ready: 11755
boot_progress_enable_screen: 12545
sys.boot_completed=1
User #0: state=RUNNING_UNLOCKED
bootctl is-slot-marked-successful 0 -> 1
Total 41 h/w sensors, 41 running 0 disabled clients:
00-00: MultiMedia1 (*) :  : playback 1
00-02: MultiMedia2 (*) :  : capture 1
```

Fastboot 重启至 ADB 为 23.56 秒。启屏事件为内核启动后 12.545 秒。系统服务 PID 759 在 17.87 秒和 432.37 秒相同。SLPI、ADSP 均运行，四颗 TFA9894 报 QS_INDEX_OK。Wi-Fi 关联后 3 包全通。蓝牙需要另行完成工厂地址配置，未计入自动启动通过项。DSP 职责尚未迁移。

## 范围与复核

- 对实际挂载的 system、system_ext、vendor 和激活 APEX 取回 VINTF 清单。product 和 odm 没有相应目录，映射为空目录。用 `/proc/config.gz` 解压文件与构建配置逐字比较，运行本目录 check-c208-vintf.sh，主机 AOSP checkvintf 返回 COMPATIBLE。
- 620 项 Vendor 文件系统标签无 unlabeled。167 个应用处理器 ELF 与两个 APEX 内的 80 个 ELF 均为 64 位。230 个满足 16 KiB 对齐，另外 17 个 SSC 依赖与同机 C208 SHA-256 一致。未放宽全局检查。
- 内核侧 101 个启动模块和 13 个 Vendor 模块对照 6472 项导入，版本未发现冲突。287 条配置规则中 223 条相符，64 条待后续阶段核对，阻断项为零。
- 无改动直接 Ninja 实测第一次 11.435 秒，第二次 5.906 秒、0 步。隔离目录中在 Ninja 之间执行 Siso 的 nothing 后，原日志只剩头行，Ninja 再次将同一输出判为缺少命令记录。避免在同一个 OUT_DIR 混用执行器。编译图、产品或 ABI 改动仍须运行 Soong 与适用的原生清理检查。
