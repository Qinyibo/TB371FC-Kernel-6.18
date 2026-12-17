# 74 · TB371FC PPS 电荷泵退出回读

- 日期：2026-12-07 北京时间。模块热加载实测约 17:09–17:10，持久化启动确认 17:17。
- 设备：`device-01`（TB371FC / Fastboot `spinel`，A 槽，`unlocked: yes`）。
- 基线：协作分支 `027b71d67f01864c8a464853a9ad092a266c1120`，ACK 6.18.65 `#15`，机内 UFS。
- 验证：`DEVICE_VERIFIED` 覆盖实机禁用 PPS 后回固定 PD、再次启泵后拔线关泵，以及刷入后模块自动加载。I²C 写读失败、使能位保持、TCPM 超时与状态不一致由宿主故障模拟覆盖。过温、近满电和总线故障未在实机注入。

## 异常退出

`CP_STOPPING` 先清除并回读 SMB1396 `0x2631` 使能位，再读 `0x2641` 的 `PRE_EN_DCDC` 状态。两项确认关泵后才请求和回读 TCPM 固定档。真实断开时接受 TCPM 离线状态。请求或回读失败时，保留退出状态和唤醒锁，由轮询重试。驱动卸载或系统关机进行有限次尝试，耗尽后报错。丢失 PPS 合约及温度、输入保护或故障状态不可读，都触发同一退出路径。

寄存器语义对照 [Qualcomm smb1398-charger.c](https://android.googlesource.com/kernel/msm/+/b12578d7731ada3b0477db98b1257e4fa537b97b/drivers/power/supply/qcom/smb1398-charger.c)，TCPM 在线档位对照 [Linux v6.18](https://github.com/torvalds/linux/blob/v6.18/drivers/usb/typec/tcpm/tcpm.c)。

## 构建与产物

内核树基线 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`，复用已运行的 `#15` 内核及其云端输出。Clang Android r596125（22.0.2），`ARCH=arm64 LLVM=1 LLVM_IAS=1 W=1`。模块与现有 `Module.symvers` 一起完成 MODPOST。构建使用 [kernel-15.config](../../evidence/2026-12-07-goodix/kernel-15.config) 加 [PS5169 配置差异](../../evidence/2026-12-07-pps-stop/kbuild-config.diff)，有效配置 SHA-256 为 `ab357f14ce1efdde30676a25bc4a8d5df9da53fa5625bcdb21e0f5fca1752558`，`Module.symvers` SHA-256 为 `2bcea7edfe205b153c34bdd76a4c8509745cee1708346933238d5f613dc0d519`。

用同一编译器调用 `make -C "$KERNEL_SRC" O="$KERNEL_OUT" M="$MODULE_SRC" ARCH=arm64 LLVM=1 LLVM_IAS=1 W=1 modules`。在候选目录保留当前 CTN730 模块，并把新 SMB1396 模块与其一起通过 `EXTRA_MODS_DIR` 传给 [云打包脚本](../../scripts/los23/native/pack-ack618-ufs-cloud.sh)，保持 `ENABLE_DP_ALTMODE=1`。云批次 `run-20261207-165636`。用 [本地打包脚本](../../scripts/los23/host/make_super_and_vbmeta.py) 将新 vendor 与平板当时 `system_a` 同哈希的镜像配对。将 EROFS 解包比较后，文件内容差异仅在 `/vendor/lib/modules/tb371fc_smb1396_pps.ko`。

| 产物 | SHA-256 |
|---|---|
| 新 SMB1396 模块 | `e4c022c816700878d61149c32951a97333c6b1ddbcd71d81e4329c43f7fbe9fa` |
| 当前 `boot_a` 镜像载荷 | `c49c0dc20a118f9f108b112167f9e34c7c7962116901609c72bc2dd67376ae16` |
| 当前 `dtbo_a` 镜像载荷 | `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8` |
| 原 `system_a` | `f37263963360851401b6f46f80bea9965aefc034175834c949206dc56f3ecb9d` |
| 新 `vendor_a` | `eff225ee88b105b41b2fb7438fb95cc19572d18eac942cf890cd17698455058a` |
| 候选 `super.img` | `e7477909c0ffd49f941af7d431e9863cd01858aecfcb71998180705f8736d8f4` |
| 本机保留的回退 `super-baseline.img` | `860900d5d237546529e237ca83a6b858fd78cbda84bb157bc7184a6812c026a1` |

## 实机记录

- 同哈希模块经 ADB 热加载后，实际 PPS 充电器使 TCPM 进入 `2`、电荷泵进入 `1`。运行中关闭 PPS，采样观测到 `TCPM=1 pump=0`，随后固定请求约 9 V、PM8150B VBUS 读数 8.95 V。重新使能后再次进入 PPS。物理拔线后观测到 `TCPM=0 pump=0`，内核回读打印 `mode=0x08`，第 6 位已清除。VBUS 采样可能保留上一次 ADC 值，断开以 TCPM 和电荷泵回读为准。
- Fastboot 核对 `spinel` / `a` / `yes` 后仅刷 `super`。预读 `fetch:super` 返回 `unknown command`，五段稀疏写入及重启均为 `OKAY`。开机后 `sys.boot_completed=1`，vendor 块设备和自动加载的模块均核对了 SHA-256。
- [实机采样](../../evidence/2026-12-07-pps-stop/pps-live-probe.txt) · [关泵内核日志](../../evidence/2026-12-07-pps-stop/pps-detach-dmesg.txt) · [Fastboot](../../evidence/2026-12-07-pps-stop/fastboot-super.txt) · [开机回读](../../evidence/2026-12-07-pps-stop/persistent-boot.txt) · [12 项故障模拟](../../evidence/2026-12-07-pps-stop/exit-state-test.txt) · [模块编译](../../evidence/2026-12-07-pps-stop/module-build.txt) · [实机采样脚本](../../tools/bringup-20261207/fastcharge-smb1396/verify-pps-stop-on-device.sh)

## 冷启动首触排查

同一 `super` 的第一次取证在 Android 锁屏等待期间遇到 USB 暂未枚举。ADB 恢复时已跨过实际首触采集窗口，随后确认黑屏时系统仍在 `Dozing`。屏幕唤醒后，GPIO68 的 `NVT-ts-spi` IRQ 从 0 增至 289，`/dev/input/event3` 有实际手指按下、抬起事件。这一轮验证了唤醒后触控链路。测试临时增加的系统息屏时间已恢复为 60 秒。[唤醒对照日志](../../evidence/2026-12-07-pps-stop/nt36523-wake-contrast.txt)

第二轮在同一候选上关机、拔线后开机，看到启动标志后接回数据线。用户确认第一次触屏即可输入 PIN。主机确认新 boot ID，锁屏会话中的 `mLastSleepTime=0`，GPIO68 IRQ 从 ADB 初次采样的 2405 增至 5421，输入设备有实触事件。结论为该候选这一次冷启动首触 `DEVICE_VERIFIED`。12 月 6 日的间歇故障本轮未复现，根因仍未确定。[首触证据](../../evidence/2026-12-07-pps-stop/nt36523-cold-first-touch.txt)
