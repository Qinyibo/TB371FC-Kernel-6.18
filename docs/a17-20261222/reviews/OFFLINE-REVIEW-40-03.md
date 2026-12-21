# TB371FC 离线深度复核报告（#40 Vendor 原生化 / #03 拔坞后 ADB 不回连）

- **生成时间**：2026-12-20
- **工作根**：`E:\TB371FC-Repair-1219`
- **执行方式**：纯离线只读源码与文档核查 + 十轮交叉复核（未操作真机、未修改任何已有文件、未动 `queue.json` / `BASELINE.md` / `OFFLINE-REVIEW-19-36-17-23-26.md`）
- **当前已验基底（引用 `BASELINE.md`）**：
  - `boot_a`：`BC12`（`native35-01a291a2-r3\BC12-0fc4c1ba.img`，31,666,176 B，`0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6`）
  - `vendor_a`：`UG35`（`build-01a291a2-r2\images\vendor-ug35.img`，110,538,752 B，`ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5`）
  - `system_a`：`MEDIA32`（1,330,266,112 B，`c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`，禁止写入）

---

## 总览

| 题号 | 主题 | 证据等级 | 唯一核心结论 | 唯一推进动作 |
|---|---|---|---|---|
| **40** | Vendor 原生化 | **源树重复入口已定位；缺 `vendor-ug35.img` 解包与运行态 `lshal`/`service list` 快照** | 仓库内 11 个原生 AIDL 服务定义齐全，但明确存在 **5 类重复/旧入口风险**（相机 7 模块双 `insmod`、`hexagonrpcd-sdsp` 双服务名+双 UID+重复挂载 `persist`、`fuse.ko` 双 `insmod`、旧指纹 HIDL 2.1 `disabled` 入口、历史 `/data/misc/*` 残留线索） | 先只读导出实机/镜像内 `/vendor/etc/init/*.rc` 清单与 `service list` / `lshal`，按本文 5 类核对表逐项确认实际落盘者，再精准清理确认被替代的旧入口 |
| **03** | 拔坞后 ADB 不回连 | **ACK 源码与历史补丁实锤；缺带坞回插首次 `dmesg` 实证** | 明确区分两层失败：① 旧 UG01 `UsbGadget.cpp:131` 遇 `ERROR` 永久早退（UG03/UG35 已改监听）；② ACK `dwc3/core.c:238,264` 先将 `current_dr_role` 置为 `DEVICE` 且**忽略 `dwc3_core_soft_reset()` 返回值**，`dwc3_gadget_init()` 失败亦不回滚角色，导致下次同角色重入被 `core.c:187` 永久拦截 | 在 `dwc3/core.c:__dwc3_set_mode()` 捕获 `soft_reset` 与 `gadget_init` 返回值，失败时回滚/标记 `current_dr_role` 以允许重入，并在带坞现场抓首次 `dmesg` 判别命中哪一分支 |

---

## 一、#40 Vendor 原生化（十轮复核结论）

### 1.1 源树原生 AIDL 服务盘点（`TB371FC-Kernel-Evolution\aosp17`）

| 组件 | 服务名 / 入口文件 | 声明接口 | UID / GID | 触发方式 | 备注 |
|---|---|---|---|---|---|
| Boot Control | `vendor.boot-tb371fc`（`bootctrl/bootctrl.rc`） | `aidl android.hardware.boot.IBootControl/default` | `root:root` | `early_hal` | 正常 |
| Camera Provider | `vendor.camera-provider`（`camera/aidl/android.hardware.camera.provider-service.tb371fc.rc`） | `aidl android.hardware.camera.provider.ICameraProvider/internal/0` | `cameraserver:audio camera input drmrpc` | `disabled`，由 `vendor.tb371fc.camera.ready=1` 启动 | 正常 |
| Fingerprint | `vendor.fingerprint-tb371fc`（`fingerprint/android.hardware.biometrics.fingerprint-service.tb371fc.rc`） | `aidl android.hardware.biometrics.fingerprint.IFingerprint/default` | `system:system input uhid` | `disabled`，由 `vendor.sys.listeners.registered=true` 启动 | 同文件含 `vendor.qseecomd`（`root:root`） |
| Gatekeeper | `vendor.gatekeeper-tb371fc`（`gatekeeper/android.hardware.gatekeeper-service.tb371fc.rc`） | `aidl android.hardware.gatekeeper.IGatekeeper/default` | `system:system` | `disabled`，由 `vendor.sys.listeners.registered=true` 启动 | 正常 |
| Health / Charger | `vendor.health-default`、`vendor.charger`（`health/android.hardware.health-service.tb371fc.rc`） | 由 VINTF fragment 声明 | `system:system` | `hal` / `charger` | `.rc` 未重复写 `interface aidl`，需核与 VINTF 一致 |
| Lights | `vendor.tb371fc-lights`（`lights/lights.tb371fc.rc`） | 由 VINTF fragment 声明 | `system:system` | `hal`（`shutdown critical`） | `.rc` 未重复写 `interface aidl`，需核与 VINTF 一致 |
| Power | `vendor.power-aidl`（`power/power.tb371fc.rc`） | `aidl android.hardware.power.IPower/default` | `system:system` | `hal` | 正常 |
| Thermal | `vendor.thermal-tb371fc`（`thermal/thermal.rc`） | `aidl android.hardware.thermal.IThermal/default` | `system:system` | `hal` | 正常 |
| USB Port | `vendor.usb-tb371fc`（`usb/usb.rc`） | `aidl android.hardware.usb.IUsb/default` | `system:system` | `hal` | 正常 |
| USB Gadget | `vendor.usb-gadget`（`usb/gadget/usb-gadget.rc`） | `aidl android.hardware.usb.gadget.IUsbGadget/default` | `system:system usb` | `hal` | 与 `init.tb371fc.gadget.rc` 分离 |
| Codec2 Venus | `vendor.tb371fc_codec2`（`venus/tb371fc-codec2-venus.rc`） | `aidl android.hardware.media.c2.IComponentStore/default` | `mediacodec:camera mediadrm drmrpc` | `hal` | 正常 |

- 板级主 `vintf/manifest.xml` 保持简洁：`target-level="202704"`，由各已安装 HAL 自带 fragment 归属。

### 1.2 已实锤的 5 类重复入口与旧路径残留风险

1. **相机 7 个内核模块在两份 `.rc` 中完全重复 `insmod`**
   - `device/lenovo/tb371fc/rootdir/init.tb371fc.rc:25-31`（`on boot`）：
     `camcc-sm8250.ko`、`i2c-qcom-cci.ko`、`s5k4h7.ko`、`hi1339_raw.ko`、`tb371fc_gt9772.ko`、`videobuf2-dma-sg.ko`、`qcom-camss.ko`。
   - `device/lenovo/tb371fc/camera/tb371fc-camera.rc:3-10`（`on init`）：**完全相同的 7 个模块**再加载一遍。
   - 影响：若两份文件同时打入 `vendor`，会在 `init` 与 `boot` 阶段重复执行 `insmod`（第二次报已存在，干扰启动日志与时序归属）。

2. **SDSP / Sensors 双套服务命名、双 UID、重复挂载 `persist`**
   - `device/lenovo/tb371fc/migration/physical/init.tb371fc.adsp.rc`：
     - `on fs` 挂载 `/mnt/vendor/persist`（与 `init.tb371fc.rc:17` 重复）；
     - 启动 `vendor.tb371fc_pd_mapper`、`vendor.tb371fc_hexagonrpcd_sdsp`（**`user root`**）；
     - `on boot` 启动 `vendor.sensors.qti` 与 `vendor.sensors-hal-2-0-multihal`。
   - `vendor/lenovo/tb371fc/sensors/hexagonrpcd.rc`：
     - `on post-fs` 执行 `cp -RP /mnt/vendor/persist/sensors/registry/. /dev/sns_reg_rw/`；
     - 启动同名二进制 `/vendor/bin/hexagonrpcd` 的 **`vendor.hexagonrpcd-sdsp`**（**`user system`**）；
     - 定义 `vendor.sensors.qti`（`class core`）。
   - 影响：`migration/physical/` 属于迁移期脚本，若与正式 `vendor/lenovo/tb371fc/sensors/hexagonrpcd.rc` 同时存在，会导致两个不同服务名和不同 UID 竞争同一 `/dev/fastrpc-sdsp`。

3. **`fuse.ko` 重复 `insmod`**
   - `device/lenovo/tb371fc/rootdir/init.tb371fc.rc:47`（`on early-init`）与 `device/lenovo/tb371fc/migration/physical/tb371fc-boot-media.rc:7`（`on early-init`）均执行 `insmod /vendor/lib/modules/fuse.ko`。

4. **旧指纹 HIDL 2.1 服务入口残留线索**
   - `device/lenovo/tb371fc/power/diagnostics/FP-ISOLATION.md:9` 明确记录：
     `etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc` 声明了 `disabled` 的 `vendor.fps_hal` 和 `tb371fc_qseecomd`（虽默认不启动，但仍可被显式拉起，与原生 AIDL `vendor.fingerprint-tb371fc` + `vendor.qseecomd` 并存）。

5. **历史 `/data/misc/*` 临时路径残留线索**
   - `device/lenovo/tb371fc/migration/remove-stalled-c2.sh:9` 提及旧 `vendor.tb371fc_c2_v4l2 /data/misc/tb371fc-c2-v4l2-service`（`etc/init/init.tb371fc.video.rc`）。
   - `patches/batch3-clean/01-sensors-9ms-fastboot/0003-board-sdsp.patch:23` 显示旧 `vendor.tb371fc_hall_lid /data/misc/tb371fc-hall-lid` 已被迁往 `/vendor/bin/tb371fc-hall-lid`。

### 1.3 证据边界与唯一解

- **明确缺口**：仓库内**没有**最新 `vendor-ug35.img` 的完整 `/vendor/etc/init/*.rc` 解包列表，也**没有**当前运行态的 `service list` / `lshal` / `ps -AZ` 全量快照，因此不能单凭源树宣称上述 5 类全部都已打入现机镜像。
- **唯一执行方案**：
  1. 在实机或解包 `vendor-ug35.img` 只读对照上述 **5 类路径**（相机 7 模块 `insmod`、`init.tb371fc.adsp.rc` vs `hexagonrpcd.rc`、`tb371fc-boot-media.rc`、指纹 `@2.1` rc、`/data/misc/` 引用）。
  2. **清理原则**：只删除确认已被正式原生入口替代的重复项——保留单一 `init` 加载点、单一 `hexagonrpcd-sdsp`（确认 `system` 或 `root` 实际生效且不冲突者）、删除已无消费者的 `fingerprint@2.1-service.rc` 与 `/data/misc/*` 残留。
  3. 同步检查 `lights.tb371fc.rc`、`health` rc 与对应 VINTF fragment 的一致性。**严禁无证据盲删共享库或引进旧兼容桥。**

---

## 二、#03 拔坞后 ADB 不回连（十轮复核结论）

### 2.1 明确拆分两层失败（严禁混为一谈）

1. **第一层（旧 UG01 用户态卡死）**：
   - `device/lenovo/tb371fc/usb/gadget/UsbGadget.cpp:129-134`：
     ```cpp
     void endpointsChanged() {
         std::lock_guard guard(lock);
         if (state == Status::ERROR) return;
         state = reconcile();
         changed.notify_all();
     }
     ```
   - 拔坞/切 host 时写 `UDC` 触发 `EBUSY`，`state` 变成 `Status::ERROR` 后，`endpointsChanged()` 永远早退，导致 Gadget HAL 不再自动重新绑定（历史文档记录 `UG03` / `UG35` 已增加内核事件监听并修复该路径）。

2. **第二层（UG03 反插回电脑：内核 `dwc3` 启动失败）**：
   - 实测现象：`dwc3 a600000.usb: failed to enable ep0out`，随后 `UDC=a600000.usb`、`state=not attached`、`current_speed=UNKNOWN`，需一次标准重置才恢复 `configured` / `high-speed`。
   - 当前直连基线（`review-01a291a2/03-live.log`）：`configured`、`high-speed`、`g1`、`IRQ 252 dwc3` 计数 `3064`、`host [device]`、`[sink]`，直连未见 `ep0out` 报错。

### 2.2 ACK 6.18.65 源码逐行核验（`review-01a291a2/03-ack.log` + `03-dwc3/`）

1. **`drivers/usb/dwc3/core.c:156-288`（`dwc3_set_prtcap` + `__dwc3_set_mode`）——确认两处耦合缺陷**：
   - `core.c:187`：
     ```c
     if (desired_dr_role == dwc->current_dr_role)
     ```
     相同角色直接早退。
   - `core.c:238` 调用 `dwc3_set_prtcap(dwc, desired_dr_role, false)`，在 `core.c:161` **提前执行**：
     ```c
     dwc->current_dr_role = mode;
     ```
   - `core.c:263-275`（`case DWC3_GCTL_PRTCAP_DEVICE:`）：
     ```c
     dwc3_core_soft_reset(dwc);          // core.c:264 —— 完全忽略返回值！
     dwc3_event_buffers_setup(dwc);
     ...
     ret = dwc3_gadget_init(dwc);        // core.c:273
     if (ret)
         dev_err(dwc->dev, "failed to initialize peripheral\n");
     break;                              // 失败不回滚 dwc->current_dr_role！
     ```
   - 而 `core.c:36-54`（`dwc3_core_soft_reset`）在 DWC31 ≥ 1.90a / DWC32 上轮询 10 × 20 ms（共约 200 ms），若 `DCTL.CSFTRST` 未清零则打 `dev_warn("DWC3 controller soft reset failed.\n")` 并返回 **`-ETIMEDOUT`**。
   - **重入死锁机理**：因为 `current_dr_role` 在第 `238` 行已被提前改成 `DEVICE`，一旦第 `264` 行 `soft_reset` 超时或第 `273` 行 `dwc3_gadget_init` 失败，**角色状态已“假装成功”**。如果仅在 `reset` 失败后简单 `return`/`break` 而不重置 `current_dr_role`，下一次拔插再次请求 `DEVICE` 时会被第 `187` 行永久挡在门外！

2. **`drivers/usb/dwc3/gadget.c:2980-3013`（`__dwc3_gadget_start`）——回滚路径核对**：
   - `dwc->eps[0]`（`ep0out`）启用失败 → `goto err0; return ret;`
   - `dwc->eps[1]`（`ep0in`）启用失败 → `goto err1; __dwc3_gadget_ep_disable(dwc->eps[0]); return ret;`（**已有正确回滚**）。
   - `gadget.c:3024-3034` 申请共享线程中断 `request_threaded_irq(..., "dwc3", dwc->ev_buf)`；停止路径第 `3062` 行执行 `free_irq(dwc->irq_gadget, dwc->ev_buf);`。

3. **历史补丁 `handoff-20261219/review-1216/ep0pack-dwc3.patch`（`gadget.c:2802-2806`）**：
   - 旧版存在 `__dwc3_gadget_start(dwc);` 忽略返回值、仍继续调用 `dwc3_gadget_run_stop(dwc, true)` 的缺陷；该补丁补齐了 `ret = __dwc3_gadget_start(dwc); if (ret) return ret;`。
   - 注意：该补丁针对旧行号，合入当前 ACK 6.18.65 时**必须先确认当前 `gadget.c` 调用方是否已检查 `__dwc3_gadget_start()` 返回值**，切勿盲打。

### 2.3 唯一最小原生修复方案

在 `drivers/usb/dwc3/core.c` 的 `__dwc3_set_mode()`（`case DWC3_GCTL_PRTCAP_DEVICE:`）中执行以下最小修改：
1. 捕获 `ret = dwc3_core_soft_reset(dwc);`，若 `ret` 非 0，打印明确错误（含 `ret`）并跳转到失败回滚分支（不要忽略超时后继续初始化 `event_buffers` 与 `gadget_init`）。
2. 当 `dwc3_core_soft_reset()` **或** `dwc3_gadget_init()` 任一失败时，**必须清除/回滚 `dwc->current_dr_role`**（例如恢复为未完成/安全值 `0` 或记录失败标志并在第 `187` 行允许相同 `desired_dr_role` 重入），确保下一次切回 `DEVICE` 不会被旧角色值早退拦截。
3. 核对当前 `drivers/usb/dwc3/gadget.c` 中 `__dwc3_gadget_start()` 的调用方是否已检查返回值；保留 `ep0in` 失败时的 `__dwc3_gadget_ep_disable(dwc->eps[0])` 回滚与 `free_irq()` 对称性。
4. **验证边界**：在有线/无线双路保底、机主在场拔坞回插时抓首次 `dmesg`，判别究竟命中 `DWC3 controller soft reset failed`、`failed to enable ep0out` 还是 `failed to initialize peripheral`。**禁止**用循环 reset、定时保活或重启 `adbd` 掩盖故障。

---

## 三、十轮复核核验记录（#40 与 #03）

| 轮次 | 复核对象 | 核验内容与结论 |
|---|---|---|
| 1 | #40 原生 AIDL 清单 | 逐份读取 `bootctrl`、`camera/aidl`、`fingerprint`、`gatekeeper`、`health`、`lights`、`power`、`thermal`、`usb`、`usb-gadget`、`venus` 全部 11 份 `.rc` 文件，核实服务名、UID/GID、触发属性与 `interface aidl` 声明。 |
| 2 | #40 相机重复加载 | 对比 `init.tb371fc.rc:25-31` 与 `camera/tb371fc-camera.rc:3-10`，逐项核实 7 个 `.ko` 模块名完全重合且加载时机不同（`boot` vs `init`）。 |
| 3 | #40 SDSP/Sensor 冲突 | 对比 `migration/physical/init.tb371fc.adsp.rc` 与 `vendor/lenovo/tb371fc/sensors/hexagonrpcd.rc`，确认两套服务名（`vendor.tb371fc_hexagonrpcd_sdsp` vs `vendor.hexagonrpcd-sdsp`）、两种 UID（`root` vs `system`）、重复挂载 `persist`。 |
| 4 | #40 `fuse.ko` 与残留路径 | 核实 `init.tb371fc.rc:47` 与 `tb371fc-boot-media.rc:7` 重复加载 `fuse.ko`；核实 `FP-ISOLATION.md:9` 指纹 `@2.1` 旧 rc；核实 `/data/misc/*` 历史入口线索。 |
| 5 | #40 边界审计 | 核实 `vintf/manifest.xml` 为 `target-level="202704"`，并明确标注仓库缺 `vendor-ug35.img` 解包 `/vendor/etc/init/*.rc` 与运行态 `lshal`/`service list` 快照，杜绝盲删。 |
| 6 | #03 第一层旧缺陷 | 逐行读取 `UsbGadget.cpp:129-134`，确认旧版 `if (state == Status::ERROR) return;` 导致 `EBUSY` 后永久失联；区分 UG03/UG35 已修复监听层。 |
| 7 | #03 第二层 `soft_reset` | 逐行读取 `03-ack.log` 与 `03-dwc3/core-320-405.txt`，确认 `core.c:264` 忽略 `dwc3_core_soft_reset()` 的 `-ETIMEDOUT` 返回值（10×20ms 轮询超时）。 |
| 8 | #03 角色重入死锁 | 核实 `core.c:161` 提前写入 `dwc->current_dr_role = mode`，而 `core.c:187` 同角色早退，失败分支不回滚角色将永久拦截重入。 |
| 9 | #03 `ep0` 回滚与 IRQ | 逐行读取 `03-dwc3/gadget-2940-3030.txt` 与 `03-ack.log:35-89`，确认 `ep0in` 失败会 `__dwc3_gadget_ep_disable(dwc->eps[0])`，`free_irq()` 对称，直连 `IRQ 252 dwc3` 计数 `3064` 正常。 |
| 10 | #03 历史补丁对照 | 核实 `ep0pack-dwc3.patch`（`gadget.c:2802-2806`）仅针对旧版 `__dwc3_gadget_start()` 返回值忽略问题；明确合入 ACK 6.18.65 前须核对实际调用方并等待带坞首次 `dmesg`。 |
