# TB371FC 电源键 Goodix 指纹、QSEECOM 兼容层与硬件 Gatekeeper 移植报告（2026-12-07）

- **测试日期**：2026-12-07（北京时间）
- **目标设备**：`device-01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`）
- **基线路线**：ACK 6.18.65（`#15`，`6.18.65-tb371fc-android16-firststage+`）+ 普通 `boot_a` + `dtbo_a` + 机内物理 UFS `super`（LineageOS 23 / Android 16）+ `userdata` + `metadata`（`recovery_a` 永久保留原厂 TWRP 未触碰）
- **源码基线**：`collab/ack618-usb-bugfix`（基线 `eee074b`，同步上游 `origin/collab/tb371fc-bringup-20261207` `c6e2bcd9022e`）

---

## 1. 阶段结论与验证矩阵

| 模块 / 功能 | 验证状态 | 关键证据 |
| :--- | :--- | :--- |
| 内核导出 `qcom_scm_qseecom_*` 4 个接口 | `DEVICE_VERIFIED` | [0014-qcom-scm-export-qseecom-compat-helpers.patch](../../patches/kernel/0014-qcom-scm-export-qseecom-compat-helpers.patch)，内核 `#15` |
| QSEECOM + ION 兼容层（`QSEOS_VERSION_14` + `ION_IOC_HEAP_QUERY`） | `DEVICE_VERIFIED` | [tb371fc_qseecom_compat.c](../../tools/bringup-20261207/fingerprint-gatekeeper-rpmb/tb371fc_qseecom_compat.c)，`QSEECOM_IOCTL_GET_QSEOS_VERSION_REQ` 返回 `0x14`，`ION_IOC_HEAP_QUERY` 返回 `0` 个通用 ION heap 兼容 `minigbm` |
| UFS RPMB `sg.ko` + `qseecomd`（10 个 QTEE listeners） | `DEVICE_VERIFIED` | `vendor.sys.listeners.registered=true`，`rpmb_ufs` 识别 LUN 1，原 PIN 解锁与 CE 解密正常 |
| `tb371fc_km64_hmac_init` 共享 HMAC 初始化 | `DEVICE_VERIFIED` | `get_hmac_sharing_parameters rc=0`，`compute_shared_hmac rc=0 check_len=32` |
| 自研 Goodix 指纹平台驱动 `/dev/goodix_fp` | `DEVICE_VERIFIED` | [tb371fc_goodix_fp.c](../../tools/biometrics/goodix-fp/tb371fc_goodix_fp.c)，PM8150L LDO11 `3.304V HPM`（`opmode=normal`），GPIO23 IRQ，GPIO85 reset，Netlink proto `25` |
| 原厂 `goodixfp` TA 与 `GF_CHIP_3956` 芯片识别 | `DEVICE_VERIFIED` | 只读挂载机内 `modem_a` 至 `/vendor/firmware_mnt`，识别 `GF_CHIP_3956`（`year=22, month=9, day=21, product_id=0x4`） |
| 原厂 QTI 硬件 Gatekeeper HIDL 1.0 | `DEVICE_VERIFIED` | 移除 `gatekeeper.nonsecure.apex` 与 `qfp-daemon`，启用 `android.hardware.gatekeeper@1.0-service-qti`，消除 `GF_ERROR_UNTRUSTED_ENROLL (1057)` |
| 电源键指纹录入 + 模板持久化 + 冷启动枚举 | `DEVICE_VERIFIED` | 重启后 `fingerprint_enumerate` 返回已存模板（`Matched: true`），不再零枚举 |
| 电源键锁屏指纹解锁 + 未录入拒绝 | `DEVICE_VERIFIED` | 已录入指纹 `authenticate_time=4ms`、`KPI time=47ms`、`total time=71ms`、`onAuthenticated(true)`（连续 2 次通过）；未录入指纹 `GF_ERROR_NOT_MATCH (1006)`、`onAuthenticated(false)` 准确拒绝；`HAL deaths: 0` |
| 冷启动零人工干预自动拉起（含 FRP 兼容别名树） | `DEVICE_VERIFIED` | 刷入 `super` 后 15s 零人工干预 `sys.boot_completed=1`，3 个 `.ko`、`vendor.tb371fc_qseecomd`、`vendor.gatekeeper-1-0`、`vendor.fps_hal` 全自动运行，已通过 [test-fingerprint-readiness.py](../../scripts/los23/native/test-fingerprint-readiness.py) 10 组回归；无接触校准后锁屏实测 `image_quality=83`、`valid_area=100`、`key_point_num=120`、`match_score=39`、`total time=77ms`、`onAuthenticated(true)`（`HAL deaths: 0`） |

---

## 2. 关键根因定位：为什么此前“能录入但解锁永远 0 分、枚举永远为 0”

### 2.1 现象特征
1. 录入阶段可顺利完成并写出 `/data/vendor_de/0/fpdata/finger_0_0.so`（111~160 KB），但随后切组 `setActiveGroup(0)` 与 `enumerate()` 永远返回计数 `0`，解锁时每次 `GF_ERROR_NOT_MATCH (1006)`、`authenticate_time=0ms`、`match_score=0`。
2. 静态核对 `goodixfp.b02` 确认其采用高通 `qsee_fts_*`（`g_file_system_type=2`）：
   - **写入**（`qsee_fts_write_file`）走 `GPFILE_SERVICE`（`listener_id=0x7000`，`libdrmfs.so` `gpfs_start`）；
   - **回读**（`fts_open`）第一步先调用 `open()` 走 `FILE_SERVICE`（`listener_id=0xa`，`libdrmfs.so` `fs_start`）。
3. 实机只读追踪 `libdrmfs.so` 的 `FILE_SERVICE`（`0x45bc` / `0x4590`）直接抓到现行：
   - `setActiveGroup(0)` 期间，`qseecomd` 的 `fs_start` 线程连续被唤醒 30 次，但每次读到的命令号全部是 **`cmd=0`**，全部返回 **`rret=-1`**；因此 `qseecomd` 从未真正执行 Linux `open()`（完美解释此前 `inotify` 在 `finger_0_0.so` 上观测到 0 事件，以及 `gf_module_info_0.so` / `gf_asp_version_info_0.so` / `backup_finger_0.so` 在每次切组都被重新写入）。

### 2.2 一行根因（`tb371fc_qseecom_compat.c`）
反汇编实机 `/vendor/lib64/libQSEEComAPI.so` 的 `QSEECom_receive_req()`（`0x6f18..0x6f20`）发现：

```asm
ldr w8, [x22, #0x1c]     ; handle->qseos_version (来自 QSEECOM_IOCTL_GET_QSEOS_VERSION_REQ)
cmp w8, #0x14            ; 严格比较是否等于 QSEOS_VERSION_14 (0x14)
b.ne 0x6fa0              ; 若不等于 0x14，直接跳过 memcpy(user_buf, ion_sbuffer, len) 并返回 0！
```

- 原厂 Qualcomm `drivers/misc/qseecom.c` 在 `QSEECOM_IOCTL_GET_QSEOS_VERSION_REQ` 中返回的是 UAPI 版本号 **`QSEOS_VERSION_14`（`0x14`）**；
- `tb371fc_qseecom_compat.c` 原先直接返回了 `qcom_scm_qseecom_get_version()` 的原始 TZ 固件版本号（如 `0x1000000`），导致 `handle->qseos_version != 0x14`；
- `gpfs_start`（`0x7000`）和 `rpmb`（`0x2000`）直接传入 `ion_sbuffer`，不依赖该 `memcpy`，因此写入和 RPMB 均正常；而 `fs_start`（`0xa`）传入栈缓冲区 `sp+0x4eb8`，跳过 `memcpy` 后永远读到全 0，导致所有 `FILE_SERVICE` 读请求全部失败。

### 2.3 修复与实机验证
- 在 [tb371fc_qseecom_compat.c](../../tools/bringup-20261207/fingerprint-gatekeeper-rpmb/tb371fc_qseecom_compat.c#L1149-L1164) 中将 `QSEECOM_IOCTL_GET_QSEOS_VERSION_REQ` 修正为返回 `0x14`（仍先调用 `qcom_scm_qseecom_get_version()` 确认 SCM 可用）。
- 云端 Clang r596125 编译产出 `tb371fc_qseecom_compat.ko`（SHA-256 `b3b67cc87357cb587f14f37232b95d16bac83a1cf7c9c56129ff3a7408ceb224`）。
- 实机重启加载该模块后（保留原 `loop48` FRP、原 PIN 与已有模板，不刷机、不重录）：
  - 冷启动 `fingerprint_enumerate` 立即枚举出已存指纹（`Matched: true`）；
  - 锁屏电源键测试：**已录入指纹 71 ms 秒解**（`authenticate_time=4ms`、`KPI time=47ms`、`total time=71ms`、`onAuthenticated(true)`，连续 2 次通过）；**未录入指纹准确拒绝**（`GF_ERROR_NOT_MATCH (1006)`、`onAuthenticated(false)`）；`HAL deaths: 0`。

---

## 3. 硬件与系统适配要点

1. **PM8150L LDO11 供电修正**：[pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh) 将 `ldo11`（`tb371fc_fp_vdd`）设为 `3304000 uV` + `regulator-initial-mode = <3>`（`RPMH_REGULATOR_MODE_HPM`），实机确认 `state=enabled uV=3304000 opmode=normal`。
2. **FRP 与 UFS RPMB 兼容别名树**：`librpmb.so` 通过 `readlink("/dev/block/bootdevice")` 匹配 `ufshc` 子串识别 UFS RPMB，而 Android `PersistentDataBlockService` 依赖 `/dev/block/bootdevice/by-name/frp` 指向现有 `loop*` FRP。启动脚本构造 `/dev/block/tb371fc-ufshc/by-name/*` 别名树（显式 `chmod 0755`，避免 `init` 默认 `umask 0077` 导致 `system` 用户 `EACCES`），映射全部真实 UFS 分区（含 `ssd`）同时保留原有 `frp` 目标，并将 `/dev/block/bootdevice -> /dev/block/tb371fc-ufshc`，两方同时满足。
3. **冷启动时序与 `qseecomd` 托管**：`vendor.tb371fc_qseecomd` 注册为独立 `init` 常驻服务（避免被 `oneshot` 退出时回收进程组误杀）；`init.tb371fc.fingerprint.rc` 在 `on early-boot`（晚于 `post-fs-data` 建 `loop48`、早于 `system_server` 启动）通过 `exec - root root -- /system/bin/sh /vendor/bin/tb371fc_fp_early.sh` 同步完成模块加载、`qseecomd` 就绪等待、`tb371fc_km64_hmac_init` 共享 HMAC 初始化以及 `vendor.gatekeeper-1-0` / `vendor.fps_hal` 拉起；开机完成后仅做兜底检查、不重启运行中的 `vendor.fps_hal`。
4. **`/dev/ion` 兼容 `minigbm`（`libdmabufheap.so`）**：由于 `/dev/ion` 在 `early-boot` 早于图形分配器创建，`android.hardware.graphics.allocator-service.minigbm` 启动时会向 `/dev/ion` 发起 `ION_IOC_HEAP_QUERY`。在 `tb371fc_qseecom_compat.c` 中实现 `TB_ION_IOC_HEAP_QUERY` 返回 `cnt=0`，既满足 `libdmabufheap.so` 的非遗留 ION 断言检查，又确保图形栈继续走 `/dev/dma_heap/system`。
5. **传感器暗场校准缓存排查经验**：若在首次通电校准瞬间手指误触电源键导致 `/data/vendor_de/0/fpdata/gf_calibration.so` / `gf_fdt_base.so` 写入脏基准，会出现 `image_quality` 跌至 `6~26`、`preprocess_time` 翻倍至 `16ms`、`GF_ERROR_ACQUIRED_IMAGER_DIRTY` 与 `match_score=0`；在手指离开电源键状态下清除这两个校准缓存文件（保留 `finger_0_*.so` 模板）并重启 `vendor.fps_hal` + 框架重新校准后，`image_quality` 立即恢复至 `83`、`preprocess_time=9ms`、`total time=77ms` 秒解。

---

## 4. 构建产物与复现

- 云端工具链：Android Clang 22.0.2 r596125，`ARCH=arm64 LLVM=1 LLVM_IAS=1`
- 内核补丁：[0014-qcom-scm-export-qseecom-compat-helpers.patch](../../patches/kernel/0014-qcom-scm-export-qseecom-compat-helpers.patch)
- Goodix 平台驱动：[tb371fc_goodix_fp.c](../../tools/biometrics/goodix-fp/tb371fc_goodix_fp.c)
- QSEECOM 兼容模块：[tb371fc_qseecom_compat.c](../../tools/bringup-20261207/fingerprint-gatekeeper-rpmb/tb371fc_qseecom_compat.c)（最终版 `.ko` SHA-256：`16f1e66d3dc845dda6730d7c429951270dbfff74e86b47ec66a390a105f38950`）
- 打包入口：[pack-ack618-ufs-cloud.sh](../../scripts/los23/native/pack-ack618-ufs-cloud.sh)（`run-20261207-142117`）
  - `boot_a.img` SHA-256：`4899650df047dd87e95f5f18b4756f14aa1ebd86ffe53586091ae99940964486`
  - `dtbo_a.img` SHA-256：`45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8`
  - `vendor-ufs.raw` SHA-256：`c1c670c86d666be84d33bb5d6ba7354f4ffc71d5ee50ad321a7102870da054e1`
  - 实机刷入 `super` 稀疏镜像 SHA-256：`38587a636629dafe94253722e566fb9d39746d4214e22083285da5bc5407700d`
