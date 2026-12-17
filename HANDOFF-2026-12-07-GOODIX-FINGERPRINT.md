# TB371FC 交接文档：电源键 Goodix 指纹（2026-12-07 12:10 北京时间）

> 基线路线不变：**ACK 6.18.65 + 普通 `boot_a` + `dtbo_a` + 机内物理 UFS `super`（LineageOS 23 / Android 16）**。
> 严禁刷写 `recovery_a`。环境要求**全程静音**，每次开机后执行 `cmd media_session volume --stream 3 --set 0` 和 `--stream 1 --set 0`。

## 最新全外设交接摘要（2026-12-07 16:45，北京时间）

**状态：TB371FC（ACK 6.18.65 + LineageOS 23 原生 UFS）全部板载硬件外设已打通并同步至 `origin/collab/ack618-usb-bugfix`。**

| 能力项 | 验证级别 | 关键实现与实机证据 | 对应提交 / 报告 |
| :--- | :--- | :--- | :--- |
| 电源键 Goodix 指纹（冷启动持久化 + 解锁） | `DEVICE_VERIFIED` | `QSEOS_VERSION_14` 修复、`TB_ION_IOC_HEAP_QUERY`、`early-boot` 独立托管 `qseecomd`，15 秒冷启动，锁屏实测 `onAuthenticated(true)` / `77ms` / `HAL deaths: 0` | `edcbb6d` · [报告 71](docs/PORTING/71-2026-12-07-GOODIX-FINGERPRINT-AND-QSEECOM-GATEKEEPER.md) |
| 浏览器 / WebView 闪退修复 + 官方应用宝 | `DEVICE_VERIFIED` | 移除 4.19 闭源 `vulkan.adreno.so` 与旧 Vulkan 声明，安装官方应用宝，用户实测浏览器正常 | `ffbb6da` |
| Type-C 数字耳机音频 | `DEVICE_VERIFIED` | 从 `primary` 移出 USB Device/Headset 并引入 `usb_audio_policy_configuration.xml`（`audio.usb.default.so`），用户实测正常 | `ffbb6da` |
| **蓝牙 A2DP 音频（Android 16 `sysbta`）** | **`DEVICE_VERIFIED`** | 从 `primary` 移出 BT A2DP 并切至 `/system/etc/sysbta_audio_policy_configuration.xml`（`a2dp_offload=false`），**用户实机蓝牙耳机播放测试通过** | `214f6cd` |
| QSEECOM `/dev/ion` 白名单保护 + 64 位软解稳态 | `DEVICE_VERIFIED` | `/dev/ion` 仅放行 QSEECOM/TA heap，默认 `ENABLE_C2_V4L2=0` 走 64 位 `c2.android.*` + `CrOS Gralloc0` | `3c332db` |
| 欢律等 App 定位识别修复（冷启动持久化） | `DEVICE_VERIFIED` | 开机自动注册启用 `network provider [mock]`，用户实测欢律通过，冷启动零干预复验通过 | `a612251` · [报告 72](docs/PORTING/72-2026-12-07-PD-PPS-FASTCHARGE-LOCATION-AND-CTN730.md) |
| PD 3.0 / PPS + SMB1396 35W 电荷泵快充 | `PARTIAL`（已实测突破 18W + PPS 电荷泵开启） | `qcom,pm8150b-typec` PD 3.0/PPS + `0015` 补丁 + `tb371fc_smb1396_pps.ko`（`i2c-16@0x34`），实测握手 9V/3A（27W）与 11V/3A（33W）PPS APDO 并开启 SMB1396 2:1 电荷泵（冷启动自动加载）；暂无 35W 头测峰值功率 | `a612251` · [报告 72](docs/PORTING/72-2026-12-07-PD-PPS-FASTCHARGE-LOCATION-AND-CTN730.md) |
| CTN730 磁吸手写笔无线充驱动 | `PARTIAL`（系统层驱动打通） | `tb371fc_ctn730.ko`（`i2c-1@0x28`）冷启动自动加载并注册 `/sys/class/power_supply/ctn730-stylus-wlc`；用户无磁吸笔 | `a612251` · [报告 72](docs/PORTING/72-2026-12-07-PD-PPS-FASTCHARGE-LOCATION-AND-CTN730.md) |
| Type-C DP Alt-Mode 外接显示 | `PARTIAL`（内核全链路绑定通过） | `PS5169@28`（`i2c-9`、`0016` 补丁）+ `usb_1_qmpphy` + `mdss_dp` + `typec_displayport`，冷启动实机确认 `/sys/class/drm/card0-DP-1` 与 `port0.0 (svid=ff01)` 上线；待外接显示器终端实测 | `6861905` · [报告 73](docs/PORTING/73-2026-12-07-TYPEC-DP-ALTMODE-PS5169.md) |

---

## 历史接手摘要（2026-12-07 14:35，北京时间）

**状态：电源键 Goodix 指纹全栈已 100% 闭环并通过实机冷启动持久化验收（`DEVICE_VERIFIED`）。** 详见 [报告 71](docs/PORTING/71-2026-12-07-GOODIX-FINGERPRINT-AND-QSEECOM-GATEKEEPER.md)。

- **解锁失败根因（`tb371fc_qseecom_compat.c`）**：`QSEECOM_IOCTL_GET_QSEOS_VERSION_REQ` 原先返回原始 TZ 固件版本而非 UAPI 版本 **`QSEOS_VERSION_14`（`0x14`）**，导致 `libQSEEComAPI.so` 的 `QSEECom_receive_req()` 跳过 `memcpy(user_buf, ion_sbuffer, len)`，`libdrmfs.so` 的 `FILE_SERVICE`（`listener_id=0xa`）永远读到 `cmd=0` 返回 `-1`，使 `goodixfp` TA 无法回读任何 `.so` 模板文件。
- **冷启动持久化修复**：
  1. `tb371fc_qseecom_compat.c` 补齐 `TB_ION_IOC_HEAP_QUERY` 返回 `cnt=0`，避免 `early-boot` 提前创建 `/dev/ion` 后 `minigbm`（`libdmabufheap.so`）断言崩溃；
  2. `init.tb371fc.fingerprint.rc` 将 `vendor.tb371fc_qseecomd` 注册为独立 `init` 常驻服务，在 `on early-boot` 同步 `exec` 执行 `/vendor/bin/tb371fc_fp_early.sh`，并对 `/dev/block/tb371fc-ufshc` 及 `by-name` 显式 `chmod 0755` 兼容原 `loop48` FRP 与 UFS RPMB；
  3. 实机刷入最终 `super` 后 **15 秒零人工干预冷启动直达桌面**（`sys.boot_completed=1`、`listeners=true`、3 个 `.ko` 与 `qseecomd` / `gatekeeper-1-0` / `fps_hal` 全自动运行），无接触校准后锁屏实测 `image_quality=83`、`valid_area=100`、`key_point_num=120`、`match_score=39`、`authenticate_time=4ms`、`total time=77ms`、`onAuthenticated(true)`，`HAL deaths: 0`。

---

### 历史接手摘要（修复前，供追溯）

**状态：移植基线可启动，Goodix 录入可完成；指纹解锁仍为 BLOCKED，根因未定。** 本摘要覆盖第 14–26 节进展。下方第 0–13 节保留历史快照，其中旧分支头、登记数和“未提交”清单不代表当前状态。

- **最后一次真机枚举：Android 登记 2 枚，Goodix HAL 返回成功但计数为 0。** 已在使用原 PIN 解锁、指纹队列空闲时复现。QSEE 调用和客户端回填流程正常返回，零计数在 Android 框架回调之前已出现；回填路径执行不证明响应字段有效。HAL 未重启，临时观察点已清理。[阶段对照](evidence/2026-12-07-goodix/enumeration-stage-correlation.txt) · [追加后复测](evidence/2026-12-07-goodix/post-append-enumeration.txt)
- **追加录入观察：** 保存返回 0，随后进入切组；未捕获切组前的枚举。只能确认追加后、切组后的零枚举，不能断言是切组丢失，也不能把 Android 的两条登记当作可用模板。Goodix HAL 与 qseecomd 看到同一个指纹目录；没有打开或导出模板。[录入记录](evidence/2026-12-07-goodix/append-enrollment-order.txt)
- **原厂与固件对照：** 当前 7 个 Goodix/QSEE 用户态程序与保存的同型号 ZUI 16.0.474 vendor 备份逐字节一致。当前 Goodix 固件的 8 个分段长度均吻合，7 条内嵌 SHA-384 摘要按序匹配；这证明当前固件内部一致，不等于已验证签名链、原厂 modem 镜像完全同版，或拿到了正常原厂的运行对照。真机设备树和配置支持当前共享内存映射类型，没有直接测量 TrustZone 端的缓冲区可见性。[原厂 vendor 对照](evidence/2026-12-07-goodix/zui-vendor-reference.txt) · [固件清单](evidence/2026-12-07-goodix/goodix-firmware-manifest.txt) · [共享内存核对](evidence/2026-12-07-goodix/scm-dma-reference.txt)
- **工作区修复，未部署：** [打包脚本](scripts/los23/native/pack-ack618-ufs-cloud.sh)在生成产物前拦截未验收的实验性 Goodix vendor 构建。实验启动脚本不再代 qseecomd 设置就绪属性，指纹服务要等原厂就绪信号、HMAC 成功和同一个 qseecomd PID 才能启动；[10 组离线回归](scripts/los23/native/test-fingerprint-readiness.py)通过。历史上也出现过 QSEE 和 HMAC 先就绪、随后仍然零枚举，因此这个修复不能视为指纹修复。[验证记录](evidence/2026-12-07-goodix/qsee-readiness-regression.txt)

### 接手顺序

1. **保护现有启动和凭据。** 保留原 PIN、两条现有登记和当前 A 槽；不刷机、不重启指纹 HAL、不清模板、不改 FRP 映射。Android 当前 FRP 路径与待打包物理路径不同，现有 PIN 成功不能作为新包验收。[FRP 路径证据](evidence/2026-12-07-goodix/framework-frp-routing.txt)
2. **下一项有区分力的对照：** 找同型号、同版的正常环境，比较一次标准枚举与安全文件服务的就绪和返回状态。只观察状态、阶段和计数，不采集模板、指纹 ID、密钥或原始响应。现有条件下不重复录入；没有切组前的可靠读数就标记未知。
3. **冷启动另设验收。** 在考虑解除打包保护前，单独验证原有 FRP 行为、原 PIN、CE 存储解锁和正常 HAL 枚举；不拼用不同候选，不把离线测试当作真机通过。

**Git 状态（汇总时）：** 本地分支为 `collab/ack618-usb-bugfix`，HEAD 为 `eee074b`。这轮的脚本、测试和证据仍在工作区，尚未提交或推送；没有完整打包或刷机。

## 0. 一句话结论

指纹链路**已打通到"能录入、能采图、能进入比对"**，但**锁屏解锁 100% 失败**（`GF_ERROR_NOT_MATCH`）。
状态：`PARTIAL` / 解锁项 `BLOCKED`。根因尚未定位，最可疑的是 **goodixfp TA 内部算法/模板加载处于降级状态**（详见第 3 节）。

## 1. 本轮之前已完成并推送的内容（`DEVICE_VERIFIED`）

远端 `origin/collab/ack618-usb-bugfix` HEAD：`dd67e78c82ed930de188f28d9ce4252747cfdaf9`

- 本地磁盘清理（约 57 GB 冗余镜像），可用空间约 58 GB。
- 相机录像 / 停止录制 / 相册 MP4 播放全部修复（CrOS gralloc0 shim、移除 OMX 与 4.19 C2、`qs_pcm.c` 换行符笔误、音频 latency 刷屏），见 [报告 70](docs/PORTING/70-2026-12-07-FLASH-LED-VIDEO-REC-AND-FLICKER-FIX.md)。用户实测“都正常了”。

## 2. 指纹工作：已验证通过的部分

| 项目 | 结果 | 证据 |
| :--- | :--- | :--- |
| 内核导出 `qcom_scm_qseecom_get_version/raw_call/alloc_dma/free_dma` | `DEVICE_VERIFIED` | [0014 补丁](patches/kernel/0014-qcom-scm-export-qseecom-compat-helpers.patch)，内核 `#15`（`Image.gz` `821901b9...`） |
| 上游 `tb371fc_qseecom_compat.ko` + `sg.ko` + `qseecomd` | `DEVICE_VERIFIED` | `/dev/qseecom`、`/dev/sg0..8`、10 个 QTEE listener 注册 |
| `tb371fc_km64_hmac_init` | `DEVICE_VERIFIED` | `get_hmac_sharing_parameters rc=0`、`compute_shared_hmac rc=0` |
| 自研 `/dev/goodix_fp` 平台驱动 | `DEVICE_VERIFIED` | [tb371fc_goodix_fp.c](tools/biometrics/goodix-fp/tb371fc_goodix_fp.c)，ioctl/netlink（proto 25）对齐 `libgf_hal.so` |
| 芯片识别 | `DEVICE_VERIFIED` | `GF_CHIP_3956`（Milan），OTP `year=22 month=9 day=21 product_id=0x4` |
| goodixfp TA 加载 | `DEVICE_VERIFIED` | 只读挂载 `modem_a` → `/vendor/firmware_mnt`，`loaded app 'goodixfp' app_id=67` |
| QTI 硬件 Gatekeeper | `DEVICE_VERIFIED` | 去掉 `gatekeeper.nonsecure.apex`，启用 `android.hardware.gatekeeper@1.0-service-qti`，`UNTRUSTED_ENROLL (1057)` 消失 |
| 设置中录入指纹 | `DEVICE_VERIFIED` | 可完整录完，生成 `finger_0_0.so`（115~160 KB） |
| 锁屏手指按下/抬起中断、采图 | `DEVICE_VERIFIED` | `GF_IRQ_FINGER_DOWN/UP`，`image_quality` 13~80，`valid_area=100`，`key_point_num` 105~128 |
| **锁屏指纹解锁** | **`BLOCKED`** | 每次 `GF_ERROR_NOT_MATCH (1006)` |

## 3. 当前阻塞点：解锁永远不匹配

### 3.1 现象（三轮重录均一致，含本轮 3.304V HPM）

认证日志每次都是：

```
[irq_image_enroll_or_authenticate] match fail and retry, fake_error_code=2002000   (或 2000000)
[gf_hal_common_authenticate_not_match] image_quality=58 valid_area=100 key_point_num=120
                                       match_score=0
                                       authenticate_time=0ms
                                       asp_time=0
```

录入日志每一帧都是：

```
[gf_hal_common_enroll_success] increase_rate=100  overlay=0  enroll_time=0~1ms  asp_time=3~43
```

### 3.2 解读

- 采图本身正常（质量、面积、特征点都在合理范围），说明 **SPI/TA 采图链路、中断、供电基本正常**。
- **`authenticate_time=0ms` + `match_score=0`**：TA 根本没有真正执行模板比对，最可能是 TA 内**已加载模板数为 0**（TA 字符串中有 `before recognize: g_fpTemplateNum=%u` 和 `no finger match` 两个快速失败分支，地址见 3.4）。
- **录入每帧 `overlay=0`、`enroll_time≈0ms`**：录入阶段每帧都被当作全新区域，没有和已有模板做拼接比对，与"TA 内存模板为空/算法降级"一致。
- `fake_error_code` 来自 TA 的 `gf_algo_return_fake_error_code`，属于 ASP 防伪统计码，在 `match fail and retry` 分支中打印，**不是**主因，是比对失败后的附带输出。

### 3.3 已排除的方向

| 方向 | 做法 | 结果 |
| :--- | :--- | :--- |
| 框架层指纹记录不同步 | 软重启框架、清空 `fpdata`、重新录入 | 仍失败 |
| `/data/vendor/goodix/gf_data` 不存在导致 FRR 库写失败 | 手动建目录 `system:system 0770` | FRR 库可写，仍失败 |
| 供电电压/模式 | LDO11 从 3.0V（`opmode=unknown`）改为 **3.304V + HPM**（`regulator-initial-mode=<3>`），实测 `uV=3304000 opmode=normal` | **仍失败**，`overlay=0` 不变 |
| Gatekeeper/HAT | 已切换 QTI 硬件 Gatekeeper，`UNTRUSTED_ENROLL` 已消失 | 与本问题无关 |

### 3.4 逆向线索（`goodixfp.b02`，段 2 vaddr=0 直接对应文件偏移）

| 地址 | 内容 |
| :--- | :--- |
| `0x2f608` 起 | `gf_algo_finger_authenticate_recognition`：打印 `g_fpTemplateNum / g_fpMaxTemplateNum / study_enable_flag`、`fingerFeatureRecognition err status` |
| `0x33cc4` | 调用比对回调，返回 0 时走 `0x33d10` → `no finger match` |
| `0x340ac` | `authenticate_time =%d` |
| `0x31a30~0x320e4` | `gf_algo_asp_get/set_feature_info`，`fid=0 not match` |
| `0x28840` / `0x288c4` | `gf_algo_return_fake_error_code` / `reset_fake_error_code`（被 `0x81094`/`0x80f78` 的 `gf_irq_authenticate` 调用） |

`libgf_hal.so` 侧：`hal_milan_init_model`（`0x403e8`，分配 `0xc3568` 字节模型并拷贝 `ASPDLWeightLight3956PM`）、`gf_hal_netlink_recv`（`0x280ec`，事件 1/2/3 入队）。

## 4. 下一步建议（按优先级）

1. **拿到 TA 自身日志（最关键）**：TA 内所有 `[gf_algo]` 日志写在 QSEE 日志缓冲区，目前 `/sys/kernel/debug/tzdbg`、`/proc/tzdbg` 都不存在。建议在 `tb371fc_qseecom_compat.c` 里补一个 QSEE log buffer 注册（`QSEOS_REGISTER_LOG_BUF` 类 SCM 调用 + 导出 debugfs 节点），读出 `g_fpTemplateNum`、`fingerFeatureRecognition err status`、模板加载/解密错误，基本可以一次定位。
2. **核对模板加载/解密路径**：`set_active_group` 后 TA 会从 `/data/vendor_de/0/fpdata/finger_0_0.so` 重新加载模板。若 TA 用到的密钥派生（keymaster 共享 HMAC、RPMB/SFS、`persist.vendor.sys.fp.uid`）与录入时不一致，会静默加载 0 条模板。可对比录入后**不重启 HAL**、立即在设置页做一次识别（排除重载问题）。
3. **核对 modfd/ION 共享内存一致性**：`tb_ion_mmap` 使用 `pgprot_writecombine`，`begin/end_cpu_access` 只有 `mb()`。若 HAL 通过 ION 缓冲区下发模板/特征给 TA，存在 CPU 缓存未刷导致 TA 读到全 0 的可能（会产生 `match_score=0`）。可试改为 `dma_sync`/uncached 映射对比。
4. **对照原厂 ZUI 行为**：如有条件，在原厂 4.19 环境抓一份同一芯片的 `GF_HAL` 录入日志，确认正常情况下 `overlay`、`enroll_time` 是否非 0，作为判断依据。
5. 解锁打通后再做：冷启动持久化（见第 5 节）、报告 71、提交推送。

## 5. 冷启动持久化（脚本已改，**尚未打包/刷入**）

当前 `super` 中的 `init.tb371fc.fingerprint.rc` 有两个问题：服务缺 `seclabel` 开机不执行；`bootdevice`/`frp` 处理沿用了上游 `loop50` 方案（UFS 原生下不存在，曾导致 `PersistentDataBlockService` 卡 `OnBootPhase_500`）。

已在本地 [pack-ack618-ufs-cloud.sh](scripts/los23/native/pack-ack618-ufs-cloud.sh) 中修改（未提交）：

- LDO11 改为 `3304000 uV` + `regulator-initial-mode = <3>`（HPM）；
- 两个服务加 `seclabel u:r:init:s0`；
- `post-fs-data` 阶段一次完成：建 `/data/vendor/tzstorage`、`/data/vendor/goodix/gf_data`；`/dev/block/bootdevice -> /dev/block/platform/soc@0/1d84000.ufshc`；对真实 `frp`（`sda5`）赋 `system:system 0660`；挂载 `modem_a`；`insmod` 三个模块；拉起 `qseecomd`、`km64_hmac_init`、QTI gatekeeper、`vendor.fps_hal`；
- `boot_completed` 阶段只做兜底，**不再 stop/start `fps_hal`**（手动重启 HAL 会让 `FingerprintInternalCleanupClient` 卡死调度队列，设置页点不进去，需要软重启框架恢复）。

## 6. 设备当前状态（`device-01`，A 槽）

| 分区 | 镜像 | SHA-256 |
| :--- | :--- | :--- |
| `boot_a` | `artifacts/2026-12-07/fp/boot_a_fp_hpm.img`（内核 #15 + LDO11 3.304V HPM DTB） | `2d11e1ee084f8df13e18ca73f507ed39d671a7fcc0cd664364a8deb3787ac1a7` |
| `super` | `super-fp-2stage.img`（QTI gatekeeper、去除 qfp-daemon/nonsecure gatekeeper） | `48bd1ecc...`（完整值见本会话记录） |
| `recovery_a` | 原厂 TWRP，**未触碰** | — |

- 已开机进桌面；**每次开机后需手动执行一次指纹拉起脚本**（命令即第 5 节 `tb371fc_fp_early.sh` 的内容，或参考上游 `step5_boot_to_desktop_fp_ready.lf.sh`）。
- 框架当前登记 1 枚指纹（`count=1, reject=10`）。
- 已设置 `persist.vendor.debug.dump_bigdata_data=true`（诊断用，打通后可清除）。
- 刷 `super` 后必须 `fastboot set_active a`，否则 A 槽重试计数耗尽会掉回 fastboot。

## 7. 未提交的本地改动

```
 M scripts/los23/native/pack-ack618-ufs-cloud.sh          # LDO11 HPM + init 持久化修正
A  tools/bringup-20261207/fingerprint-gatekeeper-rpmb/*   # 上游检出（已暂存）
?? patches/kernel/0014-qcom-scm-export-qseecom-compat-helpers.patch
?? tools/biometrics/goodix-fp/tb371fc_goodix_fp.c
?? HANDOFF-2026-12-07-GOODIX-FINGERPRINT.md
```

提交前按 `AGENTS.md` 做五项审计；`tools/bringup-20261207/` 中的 `.ko` 与二进制来自上游分支，可直接沿用。不要把云端服务器地址、凭据、设备序列号写进任何提交。

## 8. 关键路径速查

- 指纹 HAL 日志：`logcat | grep -E 'GF_HAL' | grep -v gf_ca_entry`
- 模板目录：`/data/vendor_de/0/fpdata/`；FRR 统计：`/data/vendor/goodix/gf_data/`
- TA 固件：`/vendor/firmware_mnt/image/goodixfp.mdt/.b00~.b07`（来自 `modem_a`）
- 框架状态：`dumpsys fingerprint`（关注 `Current operation`，卡住时 `stop; start` 软重启框架）
- 原厂 DTBO 节点：`goodix_fp { fp-gpio-irq=<tlmm 0x17 0>; fp-gpio-reset=<tlmm 0x55 0>; goodix_vdd-supply=<pm8150a_l11>; }`，未指定电压，也没有 SPI/pinctrl 属性（SPI 由 TZ 侧控制）。

## 9. 12:17 实机日志复核与诊断候选

12 月 7 日北京时间在 device-01 上通过 USB ADB 只读采集。设备报告 `ro.boot.hardware=tb371fc`、A 槽、内核 `6.18.65-tb371fc-android16-firststage+ #15`。对应本地候选 boot 镜像的 SHA-256 与第 6 节一致；本次没有回读分区。设备日志使用设备自身时钟，行首 01-08 只用于事件排序。[HAL 原始字段摘录](evidence/2026-12-07-goodix/hal-metrics.txt)；[运行内核有效配置](evidence/2026-12-07-goodix/kernel-15.config)。

同一 HAL PID 下连续 17 条录入记录均为 `overlay=0`，随即出现 `gf_hal_set_active_group(group_id=0)`。随后 11 条拒绝均为 `match_score=0`，其中 9 条为 0 ms、2 条为 1 ms。当前主模板和备份的文件长度均为 95754 字节。第 3.2 节对 TA 快速返回的解释仍是假设。组切换本身是否触发模板重载也尚待验证。

[诊断模块源码](tools/biometrics/goodix-fp/tb371fc_goodix_diag.c)和 [Kbuild](tools/biometrics/goodix-fp/Kbuild) 可单独构建。它使用补丁 0014 的 SCM 接口和现有 SHMBridge，在同一次开机、同一 HAL 进程内注册日志。注册成功后，debugfs 文件 `tb371fc_goodix_diag` 的权限为 0400，输出环位置和已识别的 Goodix 数值或错误事件。只有环位置表示窗口中未解析到相应记录；模板数须以实际出现的字段为准。注册成功后的缓冲区保留到系统重启。日志加密查询失败或固件启用加密时返回错误。协议参考 [SM8250 下游 tz_log.c](https://github.com/LineageOS/android_kernel_xiaomi_sm8250/blob/f3d39dae3253e7f8bb623eb83a146088f3174148/drivers/firmware/qcom/tz_log.c)。

构建使用与设备 #15 匹配的输出树，先将上述两个文件放入云端独立工作目录，在已配置的 Clang r596125 环境运行：

```sh
make -C /hy-tmp/ack-61865-planA/src/kernel_common O=/hy-tmp/ack-61865-planA/out \
    ARCH=arm64 LLVM=1 LLVM_IAS=1 M="$PWD" modules
```

候选验证状态 `UNKNOWN`。宿主机用合成的 16/32 位游标、回卷与未回卷输入验证了解析逻辑。云端 SSH 连接在认证前关闭，尚无本轮内核模块编译或实机注册结果。待同一开机中采集一次已录手指认证前后的诊断快照，如出现 `g_fpTemplateNum`，结合同时段 HAL 和错误码定位。未单独重启指纹 HAL、未改模板或刷机。工作区上游套件的 8 个文件与提交 `c6e2bcd9022e98ed75b789aa1572cadacb5e83bb` 的 Git 对象一致；其中预编译模块与本地 #15 构建产物应分别归属。

## 10. 12:22–12:27 实机注册 QSEE 日志与微秒计时

设备 device-01、A 槽、同一次 #15 启动和同一指纹 HAL 进程。云端运行内核源码树 HEAD 为 `c22205f6c5bc5c483d45ffd8d39340a505976a2a`（另含本地移植补丁），设备配置与云端输出树配置 SHA-256 均为 `1fa269625aa626657f40572a24f8c120993609a615e3f5859ba939b7d06506ae`。编译器为 Android clang 22.0.2 r596125；构建命令见第 9 节。

- 初版诊断模块 SHA-256 为 `bbf447c06750e1efb70a839d35bcfeb2b519da340376a395f2bd25a43009fa26`，加密日志能力查询返回 `-EIO`，模块加载失败。修订版用 SCM 的接口可用性查询确认该命令缺席（`rc=0 value=0`），再调用旧版日志注册接口。修订版 SHA-256 为 `9ff67ddfda355e0b87e1336f64278f25a57713ed431e3e0b22c043b66289dfb2`，云端与实机相同。设备确认诊断版本 9.1、注册 `rc=0 result=0`。临时以 root 权限挂载 debugfs 后，0400 节点可读。[注册记录](evidence/2026-12-07-goodix/diag-registration.txt)
- 用户用已录手指测试，CA 报告传输成功，应用先返回 1064，再返回 1006。同轮图像质量 76、有效面积 44、分数 0。注册后、认证结束后，环头均为 `wrap=0 offset=0`。这次在已运行的 TA 上注册，日志通路的写入条件未知。[认证记录](evidence/2026-12-07-goodix/diag-touch.txt)
- 实机 HAL 与离线样本 SHA-256 均为 `28f75af7a91ee8031cb1166a17b0529ffb521bf68c6351bc17a5c25a7ad2a5d8`。该版本在 `gf_hal_dump_performance` 里把无符号微秒计数除以 1000，向下取整。使用临时 tracefs 实例仅采集这个计数（文件偏移 0x18f88 的 x8 低 32 位）和 HAL 普通诊断格式化器的 template_count 数字（0x36f34 的 x2 低 32 位）。第二轮产生 5 条计时，均为 **0 微秒**；模板计数格式化器没有事件。该轮最后一次总耗时 165 ms，采图 22 ms、预处理 15 ms、提取特征 9 ms。采集后已删除这两个探针和实例。[微秒证据](evidence/2026-12-07-goodix/hal-precision.txt)
- 静态交叉核对使用机上同哈希的 `goodixfp.b02`（SHA-256 `355418eedc2b28769f469cdc45720e085da5ca3512147c1ed425d7247db67c7a`）。算法附近一条日志路径调用直接返回的包装函数，另一条调用动态导入的 `qsee_printf`。仍未取到 TA 内部模板数。普通 HAL 的 `template_count` 与 TA 的 `g_fpTemplateNum` 之间的关系也未验证。
- 系统日志在本轮录入之前出现过一次 HAL 枚举后 Android 清除旧的悬空框架登记。当前模板再次经历冷启动、枚举和组切换之前，须考虑同样的清理可能影响当前登记。可在受控启动中记录正常 HAL 加载、枚举返回数量与错误码，并与框架对账；无须导出密钥、指纹模板或图像。

状态为 `DEVICE_VERIFIED`（诊断模块注册、节点读取、取整前计时），`BLOCKED`（TA 模板计数和指纹解锁）。本轮没有刷写、删除模板或单独重启 HAL。模块与 debugfs 挂载仅在本次启动有效。

## 11. 12:30 冷启动首次切组和枚举

经用户授权重启 device-01。仍使用第 6 节的 A 槽和 #15 镜像，以及第 10 节的修订版诊断模块。开机 45 秒、HAL 启动前完成 QSEE 日志注册，并在实际 HAL 二进制上挂三个临时 uprobe，只读取切组返回值、枚举返回值和枚举数量。位置分别为 `0x166b0/x0`、`0x1a8d0/x0` 和 `0x1a9a4/x8`。第 10 节记录了同一 HAL 的哈希。

现刷镜像仍需手动拉起。启动前 Android 曾因 Gatekeeper 尚未注册退出 system_server。实测 `qseecomd` 因 `/dev/block/bootdevice/by-name/ssd` 缺席而退出 255。只在本次运行的 /dev 中补齐指向现有 UFS by-name 的 SSD 路径后，10 个 listener 注册，两个 Keymaster HMAC 调用均返回 0。保留现有 FRP 路径，设备之后进入桌面。开机约 134 秒显式启动 HAL，136 秒开始首次枚举。[诊断启动记录](evidence/2026-12-07-goodix/cold-diag.txt)

**实机确认首次切组返回 0，两次枚举均返回 0 且结果数量为 0。** Android 据此移除了一条旧指纹登记。重启前后主模板和备份均在磁盘上，各为 95754 字节。提前注册的日志环在首次加载和枚举后仍是 `wrap=0 offset=0`。现已确认旧指纹未出现在正常 HAL 枚举结果中，算法内部的模板数和不纳入枚举的原因仍未知。[首次枚举记录](evidence/2026-12-07-goodix/cold-enumeration.txt)

## 12. 12:33 恢复原 PIN 验证后复核枚举

第 11 节只补 SSD 路径的临时做法有缺陷。用户报告原 PIN 无法解锁，同一时间 QSEE 后端反复报告 `invalid RPMB device`。静态核对 `librpmb.so` 的 `rpmb_init`，它对 `/dev/block/bootdevice` 调用 readlink 并查找 `ufshc`。前一次运行中该路径为目录，单独增加 SSD 链接只能解决 daemon 退出，无法使 RPMB 识别 UFS。[PIN 验证失败记录](evidence/2026-12-07-goodix/cold-rpmb-pin.txt)

恢复启动时，在 /dev 下创建临时 UFS 别名树，将 `bootdevice` 链接到名称含 `ufshc` 的别名。别名沿用真实 UFS 的 by-name 项和现刷镜像原有 FRP 目标 loop48。RPMB 识别到 LUN，用户用原 PIN 成功解锁，Android 记录凭据验证及 CE 存储解锁成功。RPMB 的 wakelock 初始化仍报告 ENOENT，本轮 PIN 验证已完成。未修改锁屏凭据。此路径设置随重启消失，打包脚本版本仍待打包和实机验证。

恢复后的启动在 HAL 之前再次配置日志和枚举探针。切组返回 0，首次两次枚举仍返回 0 且数量均为 0，QSEE 日志位置仍为 0。主模板和备份文件均在，长度均为 95754 字节。该次确认 RPMB 能完成正常 PIN 验证的启动也出现零枚举。框架的旧登记在第 11 节已移除，恢复启动以同一磁盘模板文件为验证对象。[恢复及枚举记录](evidence/2026-12-07-goodix/cold-rpmb-recovery.txt)

同一次恢复启动中，用户重新录入后 Android 登记为 1，主模板和备份均更新为 111348 字节。录入成功帧出现 `overlay=70`、`64`，另一次过程帧为 `95`。录入结束后同一 HAL 再次切组，返回 0。此后未触发枚举回调，框架登记数不能代替 HAL 枚举数。用户在锁屏测试时仍无法用新录手指解锁。日志重现 `GF_ERROR_NOT_MATCH (1006)`、`match_score=0`、`authenticate_time=0ms`，其中一次有效面积 100、特征点 119。日志环保持空。探针和独立 tracefs 实例已清除。[重录与认证记录](evidence/2026-12-07-goodix/rpmb-reenrollment.txt)

## 13. 12:39 同一次开机枚举新录指纹及复测原组加载

沿用第 12 节恢复 PIN 后的开机，device-01 A 槽 #15，HAL PID 1406。用户解锁进入桌面后确认调度器为空，使用 [HIDL 2.1 枚举客户端](tools/biometrics/goodix-fp/Tb371FpEnumerate.java) 调用现有 HAL 的标准 `enumerate()`。客户端沿用框架注册的回调，未启动框架的清理任务。使用 `javac --release 8` 和 Android 36 build-tools 的 d8 生成临时 JAR，通过根权限 ADB 上的 `CLASSPATH=... app_process /system/bin Tb371FpEnumerate` 运行。HIDL 事务号按 [接口方法顺序](https://android.googlesource.com/platform/hardware/interfaces/+/refs/heads/main/biometrics/fingerprint/2.1/IBiometricsFingerprint.hal) 使用 7 和 9。枚举返回值、枚举数和切组返回值采用第 11 节同一组探针。没有记录指纹 ID。

初次直接枚举收到 HIDL 状态 0、Goodix 返回 0、结果数量 **0**。随后再次调用 `setActiveGroup(0, "/data/vendor_de/0/fpdata")`，沿用同一组和路径。切组仍返回 0，再次枚举仍为空。Android 始终登记 1 枚，HAL PID 始终为 1406，HAL deaths 为 0。该窗口内两个 CA 传输均成功，已采集的日志没有报告解密失败或无效 RPMB，QSEE 环仍为 `wrap=0 offset=0`。

用 inotify 分别监听主模板和备份，在切组与后续枚举窗口没有收到文件事件。操作结束后，单独只开关两个文件描述符作为正控，两个文件都出现了 open 和 close 事件，文件长度保持 111348 字节。已确认同组切换未在观察窗口重新打开或读取这两个文件。文件路径映射、其他存储路径以及 TA 是否保留或丢弃内存模板仍待区分。没有重启服务或改动 PIN，探针和 watcher 已清除。[枚举与文件观察记录](evidence/2026-12-07-goodix/live-enumeration.txt)

## 14. 12 月 7 日当前开机的 QSEE 启动路径基线

[只读检查脚本](tools/biometrics/goodix-fp/collect-boot-baseline.sh) 已在 device-01（TB371FC、A 槽、ACK 6.18.65）执行成功。[原始摘录](evidence/2026-12-07-goodix/boot-path-baseline.txt)。开机已完成，QSEE listener 已注册，Gatekeeper 和指纹 HAL 均在运行，HAL 死亡次数为 0。Android 登记 1 枚指纹，运行中的指纹队列为 busy；本轮没有调用枚举、重启服务、改动 PIN 或写入平板。第 13 节的 HAL 结果数 0 仍是最近一次直接枚举证据。

确认当前恢复过 PIN 的临时启动路径与待打包脚本的路径不等价：两条路径的 SSD 均解析到同一块设备，但现行 FRP 解析到 loop48，打包脚本拟直连的物理 UFS by-name FRP 解析到 sda5。未读两个分区的内容，也没有证明切换 FRP 对 PIN 或 FRP 行为的影响。**不把当前 PIN 已恢复的结果视为待打包脚本的冷启动验收，暂不刷入该候选。**

下轮在独立候选中分别验证原有 FRP 行为、原 PIN 验证和 CE 解锁；用同一只读脚本前后对照。指纹故障继续独立定位：队列空闲时确认 HAL 枚举，而不是根据 Android 记录数推断；不清模板、不把 QSEE 环空解释为没有错误。

## 15. 框架 FRP 实际路径与打包保护

[真机只读记录](evidence/2026-12-07-goodix/framework-frp-routing.txt)确认 Android 的 `ro.frp.pst` 就是 `/dev/block/bootdevice/by-name/frp`，不是独立的物理 UFS 直连路径。运行中的 FRP 路径解析到 loop48，属主 1000:1000、权限 0660；物理 UFS FRP 为 sda5，属主 0:0、权限 0600。两者不是同一个块设备；不能用修改权限代替 FRP 行为验证。PersistentDataBlockService 已发布不代表已经验证其持久化内容。本轮未读取分区内容、未修改映射、权限或设备状态。

同次开机日志复查：qseecomd 在运行，有 10 个不同的 QSEE listener 注册记录、1 次共享 HMAC 成功记录，内核环中没有 SEND_DATA 失败记录。这不是单凭可能被脚本置真的属性判断服务就绪；仍不能排除应用级错误，也不能说明 Goodix 的模板已加载。指纹调度器仍忙，没有重试 HAL 枚举。

[打包入口](scripts/los23/native/pack-ack618-ufs-cloud.sh)新增保护：当前未验收的 Goodix vendor 构建在写入任何产物前退出，不静默切换凭据提供者。 `SKIP_VENDOR=1` 的内核单独打包入口保留；明确指定 `ENABLE_FINGERPRINT=0` 只表示允许独立的不含本实验集成的 vendor 构建，不代表能沿用当前采用硬件 Gatekeeper 的数据，不能据此刷入当前设备。实测 Bash 语法、配置路径 6 组、默认正常调用提前退出通过；未执行完整云构建。下一轮须独立验证原有 FRP 行为、原 PIN、CE 存储后才能解除保护。当前没有新的指纹解锁成功证据。

更新后的只读脚本在同一开机复跑通过。`libgf_hal.so` 与 `goodixfp.b02` 的 SHA-256 均与第 10 节的离线对照样本一致，固件挂载只读。当前故障不能归因于这两个文件换版，也不能据此排除固件本身或其运行条件。复跑时队列仍忙；需要用户以原 PIN 解锁并停在桌面，等队列空闲，再在不重启 HAL 的前提下复验枚举。见同一份[证据](evidence/2026-12-07-goodix/framework-frp-routing.txt)。

## 16. 用户解锁桌面后复测同组枚举

用户用现有 PIN 解锁并保持亮屏后，确认锁屏关闭、队列空闲。沿用已经核对哈希的 HIDL 枚举客户端和 HAL，仅执行一次 `enumerate()`，没有调用 `setActiveGroup()`。HIDL 状态 0、Goodix 返回 0、结果数仍为 **0**。前后 Android 都登记 **1** 枚，HAL 进程未变、死亡数为 0、队列为空；QSEE 日志环为 `wrap=0 offset=0`。临时探针已确认清理，没有读取或改写模板、改 PIN 或重启服务。[复测证据](evidence/2026-12-07-goodix/unlocked-enumeration-repeat.txt)

该结果在未重新切组、非锁屏认证忙的窗口复现，故不再把锁屏调度竞争作为本次零枚举的解释；仍无法仅凭枚举判定是模板未加载、过滤还是返回结果填充问题。后续优先对照同版 HAL 正常环境的标准枚举行为，不清模板、不用改权限代替认证验收。

## 17. 将零枚举定位到 Goodix HAL 回调之前

对照真机同哈希的 `libgf_hal.so`：`gf_hal_common_enumerate_with_callback` 先清零输出结构，再调用下层。下层返回成功后，HAL 从该结构取计数，再向上回调。第 16 节两个实机探针分别验证了下层返回 0 和 HAL 取到的计数 0。**空结果在通知 Android 框架之前已经出现**，不是框架收到非零后才变成零。仍不能区分下层确实返回空列表、输出未写入，或客户端未正确复制响应。

只汇总现有 Goodix 进程日志：窗口内未匹配到明确的修改型 QSEE 传输失败，CA 错误行仅归类到 1006/1064；窗口包含多种操作，不能与单次枚举绑定，也不能据此排除传输或响应问题。详见[离线对照和日志统计](evidence/2026-12-07-goodix/enumeration-layer-review.txt)。没有调用 HAL、读取模板或改动设备。下一次有合适窗口时，将同一枚举的客户端状态与 HAL 侧计数关联，只观测状态和是否填充，不读原始响应；有同版正常固件的对照则优先比较。

## 18. 关联同一次枚举的 QSEE、Goodix 客户端与 HAL

用户解锁亮屏后，确认指纹队列空闲。使用[只读枚举阶段检查](tools/biometrics/goodix-fp/collect-enumeration-stages.sh)，按已核对哈希的同版程序运行一次标准枚举。[真机结果](evidence/2026-12-07-goodix/enumeration-stage-correlation.txt)记录了同一 HAL 线程的顺序：客户端进入枚举、QSEE 传输返回 0、经过响应处理和回填共同出口、客户端及 HAL 都返回 0，但 HAL 随即读到计数 **0**。Android 前后均登记 **1** 枚，HAL 未重启，队列仍为空，临时探针已确认移除。

这排除了本次 QSEE 显式传输错误和客户端提前退出跳过响应处理两种解释。经过回填路径不保证返回字段正确，不能断言 TA 的模板库确实为空。下一步用健康的同版本参考环境对照常规枚举，或者查询受支持的模板加载状态；不采集原始响应、模板、指纹 ID 或密钥。未刷机、未修改凭据，也没有写入模板。

## 19. 对照录入完成与下层保存

离线对照与真机同哈希的厂商 HAL，确认百分比录入进度和最终录入成功通知不是一回事：最终阶段先调用 `gf_hal_save`，只有下层返回成功，才走正常完成通知，失败走错误回调。结合第 12 节的 Android 登记和文件长度变化，**简单的“HAL 在保存失败后仍显示成功”不符合这条标准路径**。但现有日志没有单独记录那次保存的返回值，不能证明生成的是下次可枚举的模板。

Milan 的正常切组处理会发出下层请求，并非同一组就直接返回成功。不过第 13 节同组测试没有看到主、备模板被重开，切组成功仍不能当作磁盘重读成功。下一项有区分力的验证是对照一次自然录入末尾的保存状态与**切组前**首次枚举；先找健康的同版参考，未授权不重录、不删现有模板。详见[离线证据](evidence/2026-12-07-goodix/enrollment-save-order.txt)。本轮未修改平板。

## 20. 保存后、切组前的被动观察已就绪

普通枚举和带回调枚举对同一下层响应的计数方式不同：普通枚举扫描记录并计数，带回调枚举直接读取计数字段。两条路径的结果分别记录，不能直接互相代替。如果未自然出现保存后、第一次切组前的枚举，只记未捕获，不把切组后的零当成切组前的结果。

新增 [watch-enrollment-stages.sh](tools/biometrics/goodix-fp/watch-enrollment-stages.sh)。它不发送 HAL 请求，不录入或枚举，不访问模板；最多观察 180 秒，仅输出保存状态、切组进入及两路枚举状态/计数。仅限已核对哈希的 HAL 进程线程，使用同一时间基准。HAL 更换、日志丢失或无法核对丢失量时，结果不可用。注册清理空跑和 1 秒被动空跑均已在真机通过；无录入事件。[预检证据](evidence/2026-12-07-goodix/enrollment-watch-preflight.txt)。

下一步需用户明确同意后，通过设置只追加一枚指纹，不删除现有指纹。确认观察窗口已就绪后再由用户开始录入；如果 HAL 在保存后没有自动枚举，则本轮不能区分保存与切组，不主动插入枚举或阻挡切组。

## 21. 真机追加录入：保存成功后发生切组

经用户同意开启 120 秒被动窗口，用户用 Android 设置只追加一枚指纹，未删除原有登记。捕捉到 `enroll_save rc=0` 后进入 `group_begin`；窗口内未捕捉到普通枚举或带回调枚举。录入后的只读框架快照为 2 枚、HAL 死亡次数 0、队列空闲。临时观察点全部清除。[阶段记录](evidence/2026-12-07-goodix/append-enrollment-order.txt)。

已证实本次保存调用向 HAL 报告成功，随后发生切组。未获得切组前后真实 HAL 计数，因此不能判断这枚指纹在切组前是否可见，也不能把框架的 2 枚当成解锁恢复。后续不要求再次录入以重复同一被动流程；若再做观察，优先找同版本正常环境，或用受支持的诊断入口区分保存后和切组后的可见性。未刷机、未清模板、未推送。

## 22. 追加后的枚举仍为零，两个服务看到的是同一目录

追加并自然切组后，确认平板已解锁、调度器空闲，只复测一次标准枚举。QSEE、Goodix 客户端及 HAL 均返回 0，客户端经过回填后，HAL 枚举仍为 **0 枚**；框架前后仍为 **2 枚**，HAL 未重启，观察点已移除，未触发额外切组。[只读复测证据](evidence/2026-12-07-goodix/post-append-enumeration.txt)。可以确认新登记没有打破**切组后**零枚举，仍无法回溯切组前的计数。

同时只读核对 HAL 与 qseecomd 的进程目录视图：两个服务以同一系统 UID/GID 运行，处于同一挂载命名空间；指纹、TZ 存储及 Goodix 工作目录均指向相同目录对象。排除了两个服务因挂载不同而看到不同目录这一解释，不排除进程请求了不同文件、持久化对象未被选中或响应格式问题。没有打开模板或读取密钥，没有改动设备。下一步优先找同型号、同版 Goodix 组件的正常系统作只读对照，避免继续重复录入。

## 23. 同型号 ZUI vendor 原厂对照

找到 C17 项目保留的同型号 `vendor_a.img`：镜像清单 SHA-256 复核一致，镜像内 vendor build 自识别为 TB371FC PRC ZUI 16.0.474。本轮只读比较，不把这个离线镜像当成一台已经通过指纹解锁的原厂真机，也没有读取 secure app 固件的全部分段。[对照证据](evidence/2026-12-07-goodix/zui-vendor-reference.txt)。

当前平板上七个文件与该 vendor 对照逐字节一致：Goodix HAL、CA、硬件指纹库、QSEECom API、RPMB 库、qseecomd、指纹服务程序。因此这七个文件混用了不同版本的假设可排除；不能据此排除 TEE 固件、启动顺序或内核兼容接口问题。

原厂 init 等待 QSEE 设备节点后由 init 起 qseecomd；移植包没有原厂 `qseecomd.rc`，使用自定义的 post-fs-data 和 boot_completed 启动流程。原厂 qseecomd 本身会降为 UID/GID 1000，所以运行态为 1000 并不是异常证据。当前 QSEE 节点的属主和权限与原厂声明相符。剩下有区分力的是比较原厂正常冷启动中 QSEE、存储和 HAL 就绪的顺序，或核对兼容内核的相同行为；不能直接把这个差异认定为根因。没有操作平板、修改权限、刷机或上传。

## 24. 修正实验打包脚本的 QSEE 就绪判断

核对同哈希的原厂 `qseecomd`：它自己在监听器启动路径发布 `vendor.sys.listeners.registered=true`。此前实验打包脚本在等待两秒后会替它设置该属性，并忽略 HMAC 工具失败。改为只接受 daemon 自己的就绪信号；HMAC 有超时，只有返回成功且 daemon PID 未变化，才允许启动指纹 HAL。兜底重试也检查同一次启动的标记和当前 daemon。保留 Gatekeeper 的独立启动请求，但候选的真实冷启时序仍需另测。此前禁止默认生成未验收 Goodix vendor 的保护不变。

[10 个离线回归用例](scripts/los23/native/test-fingerprint-readiness.py)全部通过，验证未就绪、陈旧标志、HMAC 失败和进程变更都不会启动指纹 HAL。[验证记录](evidence/2026-12-07-goodix/qsee-readiness-regression.txt)。当前日志已不保留完整冷启窗口；归档中已有一次先完成监听器注册和 HMAC、再启动 HAL 仍零枚举的反例，因此本次修复是消除一个启动假成功，不是已修复指纹解锁。没有完整打包、刷机或重启平板。

## 25. 核对共享内存类型，避免误加旧式缓存同步

旧 SM8250 QSEECom 参考驱动含显式缓存维护，但移植的 qcom_tzmem 走一致性 DMA 分配。对照 Linux 6.18 ARM64：对非一致性设备，标准 DMA 映射与当前用户态 write-combine 映射选的是相同的 Normal-NC 内存类型。真机 SCM 设备树和配置未发现显式或默认的一致性开启声明，支持这条推断；本轮未读取页表，也未直接测量 TrustZone 对缓冲区的可见性。Linux DMA 代码明确区分一致性分配与 streaming DMA，不能为了模仿旧驱动直接给这块内存加 streaming sync。

已添加并在真机验证[只读 SCM 采集脚本](tools/biometrics/goodix-fp/collect-scm-dma-metadata.sh)；[配置快照、限制与引用](evidence/2026-12-07-goodix/scm-dma-reference.txt)。保持内核映射不变。下一步优先核对正常系统完整的 Goodix 签名固件是否同版，以及正常响应的状态和计数；既有 C17 归档没有独立 modem 镜像，未完成该比较。不再重复录指纹。未更改平板或构建镜像。

## 26. 验证 Goodix 固件内部分段完整性

[只读采集脚本](tools/biometrics/goodix-fp/collect-firmware-fingerprints.sh)确认当前 `/vendor/firmware_mnt` 来自 A 槽自己的 modem，vfat 以只读方式挂载。在检查的其他 vendor/ODm 固件目录没有找到同名副本。当前 Goodix 固件由一个 MDT 和 8 个分段组成，所有分段长度吻合头部声明。MDT 与 b00、b01 拼接结果一致；在摘要区 b01 里，b00 和 b02–b07 的 7 条 SHA-384 摘要各匹配一次且顺序正确。因此没有证据表明正在使用的这套文件缺段、截断或混入了与自带摘要不符的内容。没有独立验证签名链，不能据此认定它与特定 ZUI 包逐字节相同。[只读清单与限制](evidence/2026-12-07-goodix/goodix-firmware-manifest.txt)。

同版本第三方镜像的索引确认包含 modem 镜像，但限量提取未完成完整性核验，不作原厂对照结论。当前证据不支持继续重录或随意替换固件；优先对照正常环境下安全存储的初始化和标准枚举，不读取模板。未刷机、未下载整包、未改动平板。
