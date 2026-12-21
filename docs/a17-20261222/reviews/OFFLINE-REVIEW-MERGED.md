# TB371FC 两份核查合并与实机进度

2026-12-20 · 原生 Android 17 QPR2 · ACK 6.18.65

已验实装为 LED26、PHOTO25、MEDIA32。两份报告共 9 个项目。验收只认对应现象、实际消费者和回归，仓库中的参考实现不等于已安装。证据均相对 E:\TB371FC-Repair-1219。简写 R3 指 native35-01a291a2-r3。

| 编号 | 结论与实测 | 当前处理和验收缺口 |
|---|---|---|
| 40 | 实机 23 份 Vendor 启动配置。七个相机模块、FUSE、persist、SDSP 各有一处入口。11 个目标 AIDL 均注册。Goodix 2.1 库由 AIDL 指纹进程实际使用。 | 将镜像、服务、VINTF 和映射交叉校验。保留必要库，不从迁移目录推导要删的文件。 |
| 03 | UG35 已含事件监听，旧用户态早退不能直接套用。需区分角色初始化失败和 EP0 后续失败。 | 核实同源 DWC3 的复位返回值、资源退出、相同角色再入。拔坞需真实现场，直连成功不代表已修。 |
| 19 | 实机服务加载三份 V4L2 库，HEVC Main 硬编码尚未正式发布。 | 优先核对帧率、空队列、flush 和注册条件。只在服务、库、XML 同源后开放，验 1080p、2160p、EOS、回解、异常与 AVC。 |
| 36 | DP 三步候选已有隔离编译依据，尚无当前基线外屏验收。 | 同源整编后需在场验两通道 HBR2、正反插、热拔失败回滚、内屏恢复。 |
| 17 | 双路 vkjson 均返回 122974 字节。独立渲染通过，Turnip 1.3.359。较新配置要求有真实差距。 | 不再把空输出当成现行故障，不虚报版本。 |
| 23 | 内屏 DSI 缺少相应 HDR 属性，当前输出上限 8 位，系统 HDR 列表为空。 | 保持 SDR 映射。P010 可用并不证明面板和链路可以 HDR 直出。 |
| 26 | 已修并经机主确认。LED26 消除错误节点，CAM26 修权限和通知，PHOTO25 实测后摄补光。 | 维持 50 mA 上限，8 MP 已实拍，按机主要求相机收工。证据见 R3/clarity25/accepted.md。 |
| 33 | 同一有高速配套通道的电脑口两面仍是 High-Speed。PS5169 方向切换有效，供电或 EQ 不能凭日志认定。 | 先核对同板参数与独立 SuperSpeed 对照，不猜供电或均衡数值。 |
| 08D | 深睡无线调试长时超时。临时 WoWLAN 可保关联，仍有周期唤醒。睡中换线漏识别须单独追踪。 | 用户只接受硬件唤醒，保留默认策略。充电同样暂停，不增加保活、挡休眠或强制电源策略。 |

## 进度说明

相机以用户实测验收范围为准。充电、无线策略暂停。跨项目每次仅对一个候选作判断，按 NEXT.cmd 记录切换。

## 两份原始核查

下方按原文保留两份报告，供追溯证据与分歧。报告引用的旧镜像、临时路径、建议命令和“唯一解”均属于历史材料。当前设备状态以本页上方复核与 BASELINE.md 为准。

### OFFLINE-REVIEW-40-03.md

原件 SHA-256 为 0b5b58ab2df1c54ec5fa876edd29c2cde71a7b88b5e186daa868224c0c185ad5。

<details>
<summary>展开原始报告</summary>

> # TB371FC 离线深度复核报告（#40 Vendor 原生化 / #03 拔坞后 ADB 不回连）
> 
> - **生成时间**：2026-12-20
> - **工作根**：`E:\TB371FC-Repair-1219`
> - **执行方式**：纯离线只读源码与文档核查 + 十轮交叉复核（未操作真机、未修改任何已有文件、未动 `queue.json` / `BASELINE.md` / `OFFLINE-REVIEW-19-36-17-23-26.md`）
> - **当前已验基底（引用 `BASELINE.md`）**：
>   - `boot_a`：`BC12`（`native35-01a291a2-r3\BC12-0fc4c1ba.img`，31,666,176 B，`0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6`）
>   - `vendor_a`：`UG35`（`build-01a291a2-r2\images\vendor-ug35.img`，110,538,752 B，`ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5`）
>   - `system_a`：`MEDIA32`（1,330,266,112 B，`c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`，禁止写入）
> 
> ---
> 
> ## 总览
> 
> | 题号 | 主题 | 证据等级 | 唯一核心结论 | 唯一推进动作 |
> |---|---|---|---|---|
> | **40** | Vendor 原生化 | **源树重复入口已定位；缺 `vendor-ug35.img` 解包与运行态 `lshal`/`service list` 快照** | 仓库内 11 个原生 AIDL 服务定义齐全，但明确存在 **5 类重复/旧入口风险**（相机 7 模块双 `insmod`、`hexagonrpcd-sdsp` 双服务名+双 UID+重复挂载 `persist`、`fuse.ko` 双 `insmod`、旧指纹 HIDL 2.1 `disabled` 入口、历史 `/data/misc/*` 残留线索） | 先只读导出实机/镜像内 `/vendor/etc/init/*.rc` 清单与 `service list` / `lshal`，按本文 5 类核对表逐项确认实际落盘者，再精准清理确认被替代的旧入口 |
> | **03** | 拔坞后 ADB 不回连 | **ACK 源码与历史补丁实锤；缺带坞回插首次 `dmesg` 实证** | 明确区分两层失败：① 旧 UG01 `UsbGadget.cpp:131` 遇 `ERROR` 永久早退（UG03/UG35 已改监听）；② ACK `dwc3/core.c:238,264` 先将 `current_dr_role` 置为 `DEVICE` 且**忽略 `dwc3_core_soft_reset()` 返回值**，`dwc3_gadget_init()` 失败亦不回滚角色，导致下次同角色重入被 `core.c:187` 永久拦截 | 在 `dwc3/core.c:__dwc3_set_mode()` 捕获 `soft_reset` 与 `gadget_init` 返回值，失败时回滚/标记 `current_dr_role` 以允许重入，并在带坞现场抓首次 `dmesg` 判别命中哪一分支 |
> 
> ---
> 
> ## 一、#40 Vendor 原生化（十轮复核结论）
> 
> ### 1.1 源树原生 AIDL 服务盘点（`TB371FC-Kernel-Evolution\aosp17`）
> 
> | 组件 | 服务名 / 入口文件 | 声明接口 | UID / GID | 触发方式 | 备注 |
> |---|---|---|---|---|---|
> | Boot Control | `vendor.boot-tb371fc`（`bootctrl/bootctrl.rc`） | `aidl android.hardware.boot.IBootControl/default` | `root:root` | `early_hal` | 正常 |
> | Camera Provider | `vendor.camera-provider`（`camera/aidl/android.hardware.camera.provider-service.tb371fc.rc`） | `aidl android.hardware.camera.provider.ICameraProvider/internal/0` | `cameraserver:audio camera input drmrpc` | `disabled`，由 `vendor.tb371fc.camera.ready=1` 启动 | 正常 |
> | Fingerprint | `vendor.fingerprint-tb371fc`（`fingerprint/android.hardware.biometrics.fingerprint-service.tb371fc.rc`） | `aidl android.hardware.biometrics.fingerprint.IFingerprint/default` | `system:system input uhid` | `disabled`，由 `vendor.sys.listeners.registered=true` 启动 | 同文件含 `vendor.qseecomd`（`root:root`） |
> | Gatekeeper | `vendor.gatekeeper-tb371fc`（`gatekeeper/android.hardware.gatekeeper-service.tb371fc.rc`） | `aidl android.hardware.gatekeeper.IGatekeeper/default` | `system:system` | `disabled`，由 `vendor.sys.listeners.registered=true` 启动 | 正常 |
> | Health / Charger | `vendor.health-default`、`vendor.charger`（`health/android.hardware.health-service.tb371fc.rc`） | 由 VINTF fragment 声明 | `system:system` | `hal` / `charger` | `.rc` 未重复写 `interface aidl`，需核与 VINTF 一致 |
> | Lights | `vendor.tb371fc-lights`（`lights/lights.tb371fc.rc`） | 由 VINTF fragment 声明 | `system:system` | `hal`（`shutdown critical`） | `.rc` 未重复写 `interface aidl`，需核与 VINTF 一致 |
> | Power | `vendor.power-aidl`（`power/power.tb371fc.rc`） | `aidl android.hardware.power.IPower/default` | `system:system` | `hal` | 正常 |
> | Thermal | `vendor.thermal-tb371fc`（`thermal/thermal.rc`） | `aidl android.hardware.thermal.IThermal/default` | `system:system` | `hal` | 正常 |
> | USB Port | `vendor.usb-tb371fc`（`usb/usb.rc`） | `aidl android.hardware.usb.IUsb/default` | `system:system` | `hal` | 正常 |
> | USB Gadget | `vendor.usb-gadget`（`usb/gadget/usb-gadget.rc`） | `aidl android.hardware.usb.gadget.IUsbGadget/default` | `system:system usb` | `hal` | 与 `init.tb371fc.gadget.rc` 分离 |
> | Codec2 Venus | `vendor.tb371fc_codec2`（`venus/tb371fc-codec2-venus.rc`） | `aidl android.hardware.media.c2.IComponentStore/default` | `mediacodec:camera mediadrm drmrpc` | `hal` | 正常 |
> 
> - 板级主 `vintf/manifest.xml` 保持简洁：`target-level="202704"`，由各已安装 HAL 自带 fragment 归属。
> 
> ### 1.2 已实锤的 5 类重复入口与旧路径残留风险
> 
> 1. **相机 7 个内核模块在两份 `.rc` 中完全重复 `insmod`**
>    - `device/lenovo/tb371fc/rootdir/init.tb371fc.rc:25-31`（`on boot`）：
>      `camcc-sm8250.ko`、`i2c-qcom-cci.ko`、`s5k4h7.ko`、`hi1339_raw.ko`、`tb371fc_gt9772.ko`、`videobuf2-dma-sg.ko`、`qcom-camss.ko`。
>    - `device/lenovo/tb371fc/camera/tb371fc-camera.rc:3-10`（`on init`）：**完全相同的 7 个模块**再加载一遍。
>    - 影响：若两份文件同时打入 `vendor`，会在 `init` 与 `boot` 阶段重复执行 `insmod`（第二次报已存在，干扰启动日志与时序归属）。
> 
> 2. **SDSP / Sensors 双套服务命名、双 UID、重复挂载 `persist`**
>    - `device/lenovo/tb371fc/migration/physical/init.tb371fc.adsp.rc`：
>      - `on fs` 挂载 `/mnt/vendor/persist`（与 `init.tb371fc.rc:17` 重复）；
>      - 启动 `vendor.tb371fc_pd_mapper`、`vendor.tb371fc_hexagonrpcd_sdsp`（**`user root`**）；
>      - `on boot` 启动 `vendor.sensors.qti` 与 `vendor.sensors-hal-2-0-multihal`。
>    - `vendor/lenovo/tb371fc/sensors/hexagonrpcd.rc`：
>      - `on post-fs` 执行 `cp -RP /mnt/vendor/persist/sensors/registry/. /dev/sns_reg_rw/`；
>      - 启动同名二进制 `/vendor/bin/hexagonrpcd` 的 **`vendor.hexagonrpcd-sdsp`**（**`user system`**）；
>      - 定义 `vendor.sensors.qti`（`class core`）。
>    - 影响：`migration/physical/` 属于迁移期脚本，若与正式 `vendor/lenovo/tb371fc/sensors/hexagonrpcd.rc` 同时存在，会导致两个不同服务名和不同 UID 竞争同一 `/dev/fastrpc-sdsp`。
> 
> 3. **`fuse.ko` 重复 `insmod`**
>    - `device/lenovo/tb371fc/rootdir/init.tb371fc.rc:47`（`on early-init`）与 `device/lenovo/tb371fc/migration/physical/tb371fc-boot-media.rc:7`（`on early-init`）均执行 `insmod /vendor/lib/modules/fuse.ko`。
> 
> 4. **旧指纹 HIDL 2.1 服务入口残留线索**
>    - `device/lenovo/tb371fc/power/diagnostics/FP-ISOLATION.md:9` 明确记录：
>      `etc/init/android.hardware.biometrics.fingerprint@2.1-service.rc` 声明了 `disabled` 的 `vendor.fps_hal` 和 `tb371fc_qseecomd`（虽默认不启动，但仍可被显式拉起，与原生 AIDL `vendor.fingerprint-tb371fc` + `vendor.qseecomd` 并存）。
> 
> 5. **历史 `/data/misc/*` 临时路径残留线索**
>    - `device/lenovo/tb371fc/migration/remove-stalled-c2.sh:9` 提及旧 `vendor.tb371fc_c2_v4l2 /data/misc/tb371fc-c2-v4l2-service`（`etc/init/init.tb371fc.video.rc`）。
>    - `patches/batch3-clean/01-sensors-9ms-fastboot/0003-board-sdsp.patch:23` 显示旧 `vendor.tb371fc_hall_lid /data/misc/tb371fc-hall-lid` 已被迁往 `/vendor/bin/tb371fc-hall-lid`。
> 
> ### 1.3 证据边界与唯一解
> 
> - **明确缺口**：仓库内**没有**最新 `vendor-ug35.img` 的完整 `/vendor/etc/init/*.rc` 解包列表，也**没有**当前运行态的 `service list` / `lshal` / `ps -AZ` 全量快照，因此不能单凭源树宣称上述 5 类全部都已打入现机镜像。
> - **唯一执行方案**：
>   1. 在实机或解包 `vendor-ug35.img` 只读对照上述 **5 类路径**（相机 7 模块 `insmod`、`init.tb371fc.adsp.rc` vs `hexagonrpcd.rc`、`tb371fc-boot-media.rc`、指纹 `@2.1` rc、`/data/misc/` 引用）。
>   2. **清理原则**：只删除确认已被正式原生入口替代的重复项——保留单一 `init` 加载点、单一 `hexagonrpcd-sdsp`（确认 `system` 或 `root` 实际生效且不冲突者）、删除已无消费者的 `fingerprint@2.1-service.rc` 与 `/data/misc/*` 残留。
>   3. 同步检查 `lights.tb371fc.rc`、`health` rc 与对应 VINTF fragment 的一致性。**严禁无证据盲删共享库或引进旧兼容桥。**
> 
> ---
> 
> ## 二、#03 拔坞后 ADB 不回连（十轮复核结论）
> 
> ### 2.1 明确拆分两层失败（严禁混为一谈）
> 
> 1. **第一层（旧 UG01 用户态卡死）**：
>    - `device/lenovo/tb371fc/usb/gadget/UsbGadget.cpp:129-134`：
>      ```cpp
>      void endpointsChanged() {
>          std::lock_guard guard(lock);
>          if (state == Status::ERROR) return;
>          state = reconcile();
>          changed.notify_all();
>      }
>      ```
>    - 拔坞/切 host 时写 `UDC` 触发 `EBUSY`，`state` 变成 `Status::ERROR` 后，`endpointsChanged()` 永远早退，导致 Gadget HAL 不再自动重新绑定（历史文档记录 `UG03` / `UG35` 已增加内核事件监听并修复该路径）。
> 
> 2. **第二层（UG03 反插回电脑：内核 `dwc3` 启动失败）**：
>    - 实测现象：`dwc3 a600000.usb: failed to enable ep0out`，随后 `UDC=a600000.usb`、`state=not attached`、`current_speed=UNKNOWN`，需一次标准重置才恢复 `configured` / `high-speed`。
>    - 当前直连基线（`review-01a291a2/03-live.log`）：`configured`、`high-speed`、`g1`、`IRQ 252 dwc3` 计数 `3064`、`host [device]`、`[sink]`，直连未见 `ep0out` 报错。
> 
> ### 2.2 ACK 6.18.65 源码逐行核验（`review-01a291a2/03-ack.log` + `03-dwc3/`）
> 
> 1. **`drivers/usb/dwc3/core.c:156-288`（`dwc3_set_prtcap` + `__dwc3_set_mode`）——确认两处耦合缺陷**：
>    - `core.c:187`：
>      ```c
>      if (desired_dr_role == dwc->current_dr_role)
>      ```
>      相同角色直接早退。
>    - `core.c:238` 调用 `dwc3_set_prtcap(dwc, desired_dr_role, false)`，在 `core.c:161` **提前执行**：
>      ```c
>      dwc->current_dr_role = mode;
>      ```
>    - `core.c:263-275`（`case DWC3_GCTL_PRTCAP_DEVICE:`）：
>      ```c
>      dwc3_core_soft_reset(dwc);          // core.c:264 —— 完全忽略返回值！
>      dwc3_event_buffers_setup(dwc);
>      ...
>      ret = dwc3_gadget_init(dwc);        // core.c:273
>      if (ret)
>          dev_err(dwc->dev, "failed to initialize peripheral\n");
>      break;                              // 失败不回滚 dwc->current_dr_role！
>      ```
>    - 而 `core.c:36-54`（`dwc3_core_soft_reset`）在 DWC31 ≥ 1.90a / DWC32 上轮询 10 × 20 ms（共约 200 ms），若 `DCTL.CSFTRST` 未清零则打 `dev_warn("DWC3 controller soft reset failed.\n")` 并返回 **`-ETIMEDOUT`**。
>    - **重入死锁机理**：因为 `current_dr_role` 在第 `238` 行已被提前改成 `DEVICE`，一旦第 `264` 行 `soft_reset` 超时或第 `273` 行 `dwc3_gadget_init` 失败，**角色状态已“假装成功”**。如果仅在 `reset` 失败后简单 `return`/`break` 而不重置 `current_dr_role`，下一次拔插再次请求 `DEVICE` 时会被第 `187` 行永久挡在门外！
> 
> 2. **`drivers/usb/dwc3/gadget.c:2980-3013`（`__dwc3_gadget_start`）——回滚路径核对**：
>    - `dwc->eps[0]`（`ep0out`）启用失败 → `goto err0; return ret;`
>    - `dwc->eps[1]`（`ep0in`）启用失败 → `goto err1; __dwc3_gadget_ep_disable(dwc->eps[0]); return ret;`（**已有正确回滚**）。
>    - `gadget.c:3024-3034` 申请共享线程中断 `request_threaded_irq(..., "dwc3", dwc->ev_buf)`；停止路径第 `3062` 行执行 `free_irq(dwc->irq_gadget, dwc->ev_buf);`。
> 
> 3. **历史补丁 `handoff-20261219/review-1216/ep0pack-dwc3.patch`（`gadget.c:2802-2806`）**：
>    - 旧版存在 `__dwc3_gadget_start(dwc);` 忽略返回值、仍继续调用 `dwc3_gadget_run_stop(dwc, true)` 的缺陷；该补丁补齐了 `ret = __dwc3_gadget_start(dwc); if (ret) return ret;`。
>    - 注意：该补丁针对旧行号，合入当前 ACK 6.18.65 时**必须先确认当前 `gadget.c` 调用方是否已检查 `__dwc3_gadget_start()` 返回值**，切勿盲打。
> 
> ### 2.3 唯一最小原生修复方案
> 
> 在 `drivers/usb/dwc3/core.c` 的 `__dwc3_set_mode()`（`case DWC3_GCTL_PRTCAP_DEVICE:`）中执行以下最小修改：
> 1. 捕获 `ret = dwc3_core_soft_reset(dwc);`，若 `ret` 非 0，打印明确错误（含 `ret`）并跳转到失败回滚分支（不要忽略超时后继续初始化 `event_buffers` 与 `gadget_init`）。
> 2. 当 `dwc3_core_soft_reset()` **或** `dwc3_gadget_init()` 任一失败时，**必须清除/回滚 `dwc->current_dr_role`**（例如恢复为未完成/安全值 `0` 或记录失败标志并在第 `187` 行允许相同 `desired_dr_role` 重入），确保下一次切回 `DEVICE` 不会被旧角色值早退拦截。
> 3. 核对当前 `drivers/usb/dwc3/gadget.c` 中 `__dwc3_gadget_start()` 的调用方是否已检查返回值；保留 `ep0in` 失败时的 `__dwc3_gadget_ep_disable(dwc->eps[0])` 回滚与 `free_irq()` 对称性。
> 4. **验证边界**：在有线/无线双路保底、机主在场拔坞回插时抓首次 `dmesg`，判别究竟命中 `DWC3 controller soft reset failed`、`failed to enable ep0out` 还是 `failed to initialize peripheral`。**禁止**用循环 reset、定时保活或重启 `adbd` 掩盖故障。
> 
> ---
> 
> ## 三、十轮复核核验记录（#40 与 #03）
> 
> | 轮次 | 复核对象 | 核验内容与结论 |
> |---|---|---|
> | 1 | #40 原生 AIDL 清单 | 逐份读取 `bootctrl`、`camera/aidl`、`fingerprint`、`gatekeeper`、`health`、`lights`、`power`、`thermal`、`usb`、`usb-gadget`、`venus` 全部 11 份 `.rc` 文件，核实服务名、UID/GID、触发属性与 `interface aidl` 声明。 |
> | 2 | #40 相机重复加载 | 对比 `init.tb371fc.rc:25-31` 与 `camera/tb371fc-camera.rc:3-10`，逐项核实 7 个 `.ko` 模块名完全重合且加载时机不同（`boot` vs `init`）。 |
> | 3 | #40 SDSP/Sensor 冲突 | 对比 `migration/physical/init.tb371fc.adsp.rc` 与 `vendor/lenovo/tb371fc/sensors/hexagonrpcd.rc`，确认两套服务名（`vendor.tb371fc_hexagonrpcd_sdsp` vs `vendor.hexagonrpcd-sdsp`）、两种 UID（`root` vs `system`）、重复挂载 `persist`。 |
> | 4 | #40 `fuse.ko` 与残留路径 | 核实 `init.tb371fc.rc:47` 与 `tb371fc-boot-media.rc:7` 重复加载 `fuse.ko`；核实 `FP-ISOLATION.md:9` 指纹 `@2.1` 旧 rc；核实 `/data/misc/*` 历史入口线索。 |
> | 5 | #40 边界审计 | 核实 `vintf/manifest.xml` 为 `target-level="202704"`，并明确标注仓库缺 `vendor-ug35.img` 解包 `/vendor/etc/init/*.rc` 与运行态 `lshal`/`service list` 快照，杜绝盲删。 |
> | 6 | #03 第一层旧缺陷 | 逐行读取 `UsbGadget.cpp:129-134`，确认旧版 `if (state == Status::ERROR) return;` 导致 `EBUSY` 后永久失联；区分 UG03/UG35 已修复监听层。 |
> | 7 | #03 第二层 `soft_reset` | 逐行读取 `03-ack.log` 与 `03-dwc3/core-320-405.txt`，确认 `core.c:264` 忽略 `dwc3_core_soft_reset()` 的 `-ETIMEDOUT` 返回值（10×20ms 轮询超时）。 |
> | 8 | #03 角色重入死锁 | 核实 `core.c:161` 提前写入 `dwc->current_dr_role = mode`，而 `core.c:187` 同角色早退，失败分支不回滚角色将永久拦截重入。 |
> | 9 | #03 `ep0` 回滚与 IRQ | 逐行读取 `03-dwc3/gadget-2940-3030.txt` 与 `03-ack.log:35-89`，确认 `ep0in` 失败会 `__dwc3_gadget_ep_disable(dwc->eps[0])`，`free_irq()` 对称，直连 `IRQ 252 dwc3` 计数 `3064` 正常。 |
> | 10 | #03 历史补丁对照 | 核实 `ep0pack-dwc3.patch`（`gadget.c:2802-2806`）仅针对旧版 `__dwc3_gadget_start()` 返回值忽略问题；明确合入 ACK 6.18.65 前须核对实际调用方并等待带坞首次 `dmesg`。 |

</details>

### OFFLINE-REVIEW-19-36-17-23-26.md

原件 SHA-256 为 2605885c41c01220b4d6b55538bab4147f2f54a361f86f0f5957623ea1a17de4。

<details>
<summary>展开原始报告</summary>

> # TB371FC 离线深度复核报告（19 / 36 / 17 / 23 / 26 / 33 / 08D）
> 
> - **生成时间**：2026-12-20
> - **工作根**：`E:\TB371FC-Repair-1219`
> - **执行方式**：纯离线只读核查 + 三轮连续复核（未操作真机、未修改任何已有文件、未修改 `queue.json` / `BASELINE.md` / `MASTER.md`、未打开运行中的 `wsl\ext4.vhdx`）
> - **当前已验基底（引用 `BASELINE.md`）**：
>   - `boot_a`：`BC12`（`native35-01a291a2-r3\BC12-0fc4c1ba.img`，31,666,176 B，`0fc4c1ba32792ffa33d4891443695cf35951000086938811f74514ea90a47ac6`）
>   - `vendor_a`：`UG35`（`build-01a291a2-r2\images\vendor-ug35.img`，110,538,752 B，`ed7d852016e63d2a2958a0b00fc44d08ab105f6dad538af5705f673c510faac5`）
>   - `system_a`：`MEDIA32`（1,330,266,112 B，`c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`，禁止写入）
> 
> ---
> 
> ## 总览：唯一解与证据等级
> 
> | 题号 | 主题 | 证据等级 | 唯一核心结论 | 唯一推进动作 |
> |---|---|---|---|---|
> | **26** | 闪光灯双节点重复探测 | **本地源码实锤** | `base.dts` 将 `led-controller@d300` 错挂 `pmic@4`；`0001-camera.patch` 新增 `pmic@5/led-controller@d300` 并覆写 `pmic@4` 属性，但漏禁/漏删 `pmic@4/led-controller@d300`，且 `check.sh` 漏检 | 删 `pmic@4` 重复覆写 + 禁用/删除 `@4:d300` + 在 `check.sh` 补反向断言 |
> | **19** | HEVC Main 硬件编码接入 | **补丁与源码已锁定**（缺完整 AOSP 树） | 正式服务已加载 3 份 V4L2 库但 XML 未发布；`EncodeComponent.cpp`、`EncodeInterface.cpp`、`V4L2Encoder.cpp` 各有 1 处缺陷/不对称 | 在干净 AOSP 17 QPR2 树内按顺序合入补丁并同包重编发布，严禁只改 XML |
> | **36** | DP 失败回滚与外屏 | **补丁链与隔离编译已验**（缺带坞现场） | 三连补丁 `36-v2 → 36-after-v2 → 36-pm` 修复了失败回滚、假连接通知与 PM 引用归属；Pin D 历史实显 2560×1440@60 | 合入同源 ACK 6.18.65 整编，在安全双路现场按 2 lane HBR2 验收 |
> | **17** | OpenGL ES / Vulkan 与 `vkjson` 空输出 | **Profile 差距已定位；`vkjson` 缺实机原始日志** | Turnip 实测 1.3.359，而 A17 Profile 要求 1.4.335；上游 `GpuService::cmdVkjson()` 无条件 `return NO_ERROR;` 解释了空输出仍 `rc=0` | 实机只读对照独立 `vkjson` 与 `cmd gpu vkjson` + `logcat -d -s vkjson vulkan gpuservice` |
> | **23** | 内屏 10 位 HDR 输出 | **断点在 HWC/Display 层；缺 DRM/HWC 原始读数** | 解码/P010/BT.2020 PQ 元数据已送达 SF；`supportedHdrTypes=[]`、`wide color=0`、色彩模式仅 `0`，引发 `forceClientComposition=true` | 实机只读读取 DRM `max bpc` / `HDR_OUTPUT_METADATA` / `Colorspace` 与 HWC `GetHdrCapabilities` 后决定修上报还是保持 SDR 映射 |
> | **33** | USB 3.x 直连仍运行在 USB 2.0 | **主机侧/DWC3/PS5169 极性与 LFPS 已排净；锁定线材与 PS5169 EQ/VCC 缺口** | 电脑 #3/#23 互为高速配对口；DWC3 目标 `DEVSPD=5`（SSP）；PS5169 正确切换 `0x40=0xd0`、`0x8d/0x90=0x01`，但内核报 `vcc` 走 `dummy regulator` 且缺失 `parade,usb-rx/tx-eq-db` | 先用已知在别机跑通 5/10Gbps 的线做单变量交叉验证；若仍 High，则在 DT 为 `ps5169@28` 补齐 `vcc-supply` 与 `usb-rx/tx-eq-db` |
> | **08D** | 拔线长休眠后无线调试离线 & 睡中接线漏识别 | **两项均已用原始日志实锤** | ① 关 WoWLAN 时 s2idle 0.07s 即主动 `DEAUTH_LEAVING`；开 WoWLAN 保住关联（`deauth=1/assoc=2/fw_boots=2`）但触发 `IRQ 193 PCIe PME` 约每 5.37s 唤醒循环，且 s2idle 冻结 `adbd` 致 ~1 分钟调试超时（`connection not acknowledged`）；② 睡中接线漏识别实锤 PMIC 硬件已见 `1307=01, 1308=01, 150b=2b`，但 `qcom_pmic_typec` 未同步/漏唤醒 | ① 不把临时 WoWLAN 当永久修复，先查 `IRQ 193 PCIe PME` 源与 `adbd`/mDNS 在 s2idle 的冻结策略；② 在 `qcom_pmic_typec_port.c` 补查 `suspend/resume`、`enable_irq_wake()` 与重读 `1307/1308/150b` |
> 
> ---
> 
> ## 一、#26 闪光灯双节点重复探测（已坐实唯一根因）
> 
> ### 1.1 已核实的完整证据链
> 
> 1. **基础设备树挂错 PMIC**
>    - `incoming-desktop\20261219-195514\capture-text\TB371FC-20261216-OpenCode\01-usb\boot-lpm02\work\base.dts:4848-4868`
>    - `incoming-desktop\20261219-195514\capture-text\TB371FC-20261216-OpenCode\01-usb\boot-lpm02\work\cand-check.dts:4849-4869`
>    - 上述两份 DTS 中，`led-controller@d300`（`status = "okay"`，`compatible = "qcom,pm8150l-flash-led\0qcom,spmi-flash-led"`）均挂载在 **`pmic@4`（`reg = <0x04 0x00>`）** 下。
> 
> 2. **同机 C17 对照布局证实正确位置在 `pmic@5`**
>    - `build-01a291a2-r2\compare\59177f6c48\c17\patches\base\board.patch:4787-4814`
>    - C17 中 `pmic@5`（`reg = <0x05 0x00>`）持有 `led-controller@d300`，而 **`pmic@4`（`reg = <0x04 0x00>`）下为空**。
> 
> 3. **相机/闪光灯补丁引入重复覆写且漏禁旧子节点（直接根因）**
>    - 文件：`TB371FC-Kernel-Evolution\aosp17\device\lenovo\tb371fc\patches\batch3-clean\04-camera-s5k4h7-hi1339-flash\0001-camera.patch`
>    - 目标新文件：`arch/arm64/boot/dts/qcom/sm8250-tb371fc-camera.dtsi`（补丁第 1–5 行、第 165–191 行）
>    - 该补丁：
>      - 新增了 `&{/soc@0/spmi@c440000}/pmic@5/led-controller@d300`（正确）；
>      - **同时**重新声明了 `pmic@4` 的 `compatible = "qcom,pm8150l", "qcom,spmi-pmic";` 与 `reg = <4 0>;`；
>      - **未对** `pmic@4/led-controller@d300` 执行 `status = "disabled";` 或 `/delete-node/`。
> 
> 4. **实机内核原始日志 100% 吻合**
>    - `build-01a291a2-r2\field-key-after.log:11-12`：
>      ```text
>      [    3.336247] tb371fc-torch-led c440000.spmi:pmic@4:led-controller@d300: error -ENODEV: Failed to read FLASH_TYPE_REG
>      [    3.370611] leds-qcom-flash c440000.spmi:pmic@4:led-controller@d300: Read flash LED module type failed, rc=-19
>      ```
>    - `native35-01a291a2-r3\boot-health.log:7-9`：
>      ```text
>      [    3.464469] OF: overlay: WARNING: memory leak will occur if overlay removed, property: /soc@0/spmi@c440000/pmic@4/compatible
>      [    3.464475] OF: overlay: WARNING: memory leak will occur if overlay removed, property: /soc@0/spmi@c440000/pmic@4/reg
>      [    3.464732] tb371fc-torch-led c440000.spmi:pmic@4:led-controller@d300: error -ENODEV: Failed to read FLASH_TYPE_REG
>      ```
>    - 队列 `queue.json:416` 记录：在 `@5` 覆盖节点后，`3.361s` 读出类型 `18/04`，`/sys/class/leds/white:torch/device` 实际绑定在 `0-05` 的 `tb371fc-torch-led`（未点灯）。
>    - **对旧文档的修正**：2026-12-16 的 `handoff-20261219\review-1216\periph-issue.md` 仍停留在“两条驱动名不足以证明重复占用 / 未知是否有实物”；现已结合实机日志与 DTS 源码彻底收窄为**残留 `pmic@4/led-controller@d300` 无效节点引发双驱动轮流探测 `-ENODEV`**。
> 
> 5. **校验脚本漏检**
>    - `TB371FC-Kernel-Evolution\aosp17\device\lenovo\tb371fc\patches\batch3-clean\check.sh:59` 仅断言：
>      ```bash
>      test "$(fdtget -ts combined.dtb /soc@0/spmi@c440000/pmic@5/led-controller@d300 compatible)" = 'qcom,pm8150l-flash-led qcom,spmi-flash-led'
>      ```
>    - 未检查 `pmic@4/led-controller@d300` 是否已被禁用或移除。
> 
> ### 1.2 唯一解
> 
> - **Overlay / `.dtsi` 路径**（`sm8250-tb371fc-camera.dtsi`）：
>   1. 移除对 `pmic@4` 上 `compatible`、`reg`、`#address-cells`、`#size-cells` 的重复覆写（消除 `OF: overlay: WARNING`）。
>   2. 显式禁用残留子节点：
>      ```dts
>      &{/soc@0/spmi@c440000/pmic@4/led-controller@d300} {
>          status = "disabled";
>      };
>      ```
>   3. 保留 `pmic@5/led-controller@d300` 原样不动。
> - **若直接修改基础 DTS 源码**：直接删除 `pmic@4` 下的整个 `led-controller@d300` 块即可，无需 overlay。
> - **门禁补充**（`batch3-clean\check.sh:59` 后）：断言 `/soc@0/spmi@c440000/pmic@4/led-controller@d300` 不存在，或其 `status` 等于 `disabled`。
> - **安全边界**：无人值守阶段禁止点灯测试，仅验证内核启动无 `@4:d300` `-ENODEV`、无 `OF: overlay` 警告且 `white:torch` 仍正常绑定 `0-05`。
> 
> ---
> 
> ## 二、#19 HEVC Main 硬件编码接入
> 
> ### 2.1 已核实的实机与源码证据
> 
> 1. **实机服务已加载 V4L2 库，但 XML 未暴露 HEVC 硬编**
>    - `review-01a291a2\19-live.log`：
>      - 服务 `android.hardware.media.c2.IComponentStore/default` 正在运行。
>      - `/vendor/etc/media_codecs_c2.xml` SHA-256：`659862c3958fc10e0cc83506d330824b8fac259839864c9057f97dc94c0d33d8`
>      - 当前 `<Encoders>` 仅包含 `c2.v4l2.avc.encoder`。
>    - `review-01a291a2\19-elf.log`：
>      - `/vendor/lib64/libv4l2_codec2_common.so`：`e2db4c0648471149bb324ad90281ccdbbb1d1f4a68e1ef6b736564cdd0bc5fb8`
>      - `/vendor/lib64/libv4l2_codec2_components.so`：`6e581c9532245a32fd40f5e444cf544e4cb11bbf9f5d39e8dd7cddf37857df8e`
>      - `/vendor/lib64/libv4l2_codec2_v4l2.so`：`af1cb5b68a025757da9741da5c5e4419bef8ab3eb4909fbc32fc25a38e0887af`
> 
> 2. **组件注册已存在**
>    - `round1\v4l2\v4l2\V4L2ComponentStore.cpp:41-42` 已调用：
>      ```cpp
>      builder.encoder(V4L2ComponentName::kHEVCEncoder, VideoCodec::HEVC,
>                      &V4L2ComponentFactory::create);
>      ```
> 
> 3. **已核实的三处源码缺陷 / 不一致**
>    - **缺陷 A（空指针与缺少早退）**：`round1\v4l2\components\EncodeComponent.cpp:843-858` 的 `fetchOutputBlock()` 在 `status != C2_OK` 时调用 `reportError(status)` 后**缺少 `return;`**，会继续执行 `*buffer = std::make_unique<BitstreamBuffer>(std::move(block), 0, size);`，且未检查 `!block`。
>      - `review-01a28ecc\19-source.patch` 已正确修为 `if (status != C2_OK || !block)` → `buffer->reset()` → `reportError(error)` → `return;`。
>    - **缺陷 B（HEVC 帧率参数定义不对称）**：`round1\v4l2\components\EncodeInterface.cpp:184-204` 的 `HEVCProfileLevelSetter` 明确限制 HEVC 为 `PROFILE_HEVC_MAIN`、`128×128`–`3840×2160`、`frameRate.v.value > 0 && frameRate.v.value <= 30`、`bitrate` `1–40000000`。但 `Initialize()` 第 265–270 行的 `mFrameRate` 仅写了 `C2F(mFrameRate, value).greaterThan(0.)`，未像 `mInputVisibleSize`（第 259–260 行）和 `mBitrate`（第 274 行）那样按 `hevc` 收窄范围。
>    - **缺陷 C（销毁断言顺序与 `streamoff` 失败路径）**：`round1\v4l2\v4l2\V4L2Encoder.cpp`
>      - 第 383–388 行 `handleFlushRequest()`：`queue->streamoff()` 失败调 `onError()` 后仍继续清空 `mEncodeRequests`、`mInputBuffers`、`mOutputBuffers`。
>      - 第 1063–1081 行 `destroyInputBuffers()` / `destroyOutputBuffers()`：`ALOG_ASSERT(!mInputQueue->isStreaming())` 与 `ALOG_ASSERT(!mOutputQueue->isStreaming())` **排在 `if (!mInputQueue ...)` / `if (!mOutputQueue ...)` 空指针检查之前**。
> 
> 4. **XML 范围与历史限制**
>    - `review-01a28ecc\19-xml.patch` 新增 `c2.v4l2.hevc.encoder`（`video/hevc`）：`size 128x128..3840x2160`、`alignment 2x2`、`bitrate 1-40000000`、`frame-rate 1-30`，与 `HEVCProfileLevelSetter` 一致。
>    - 重要：`round1\v4l2` 仅是 `external/v4l2_codec2` 的 26 个文件副本，且**已依次应用 `a17-v4l2.patch` 与 `P1V05/source/hevc-main.patch`**，**禁止重复叠加**。仓库内没有完整 AOSP 17 QPR2 编译树，因此离线不能产出正式服务二进制。
> 
> ### 2.2 唯一解（含三轮复核对 `mFrameRate` 的重要修正）
> 
> 在**完整干净的 AOSP 17 QPR2 源码树**中，按以下顺序一次完成并同包编译发布（**严禁只改 XML**）：
> 
> 1. 将 `external/v4l2_codec2` 固定到 `3eabef81d95df571c075a6007e56d41e1bcc4f86`，依次应用：
>    - `device/lenovo/tb371fc/venus/a17-v4l2.patch`
>    - `incoming-desktop/20261219-195514/capture-text/TB371FC-20261215-P0/P1V05/source/hevc-main.patch`
>    - `review-01a28ecc/19-source.patch`
> 2. 在 `components/EncodeInterface.cpp:268` **仅收窄 HEVC 分支**（三轮复核修正：不可改动非 HEVC 分支的 `greaterThan(0.)`，也不可把 HEVC 下限写成 `0.` 以免与 setter 及 XML `1-30` 冲突）：
>    ```cpp
>    .withFields({hevc ? C2F(mFrameRate, value).inRange(1., 30.)
>                      : C2F(mFrameRate, value).greaterThan(0.)})
>    ```
> 3. 在 `v4l2/V4L2Encoder.cpp:1066, 1076` 将空指针检查移至 `ALOG_ASSERT` 之前（`if (!mInputQueue) return;` / `if (!mOutputQueue) return;`），避免空指针解引用断言崩溃；在 `handleFlushRequest()` 中核查 `streamoff()` 失败后的资源归属。
> 4. 与 `review-01a28ecc/19-xml.patch` **同步构建并打包**正式 Codec2 服务及三份 `libv4l2_codec2_*.so`。
> 5. **实机验收门槛**：普通 `MediaCodec` 客户端实际选中 `c2.v4l2.hevc.encoder` 完成 1080p/2160p 编码、EOS、回解核对 PTS/像素、超范围明确拒绝，并完成 AVC 回归及编→解切换稳定性验证（关联 #20）。
> 
> ---
> 
> ## 三、#36 DP 失败回滚与外屏
> 
> ### 3.1 已核实的实机与离线证据
> 
> - **当前实机状态**（`review-01a291a2\36-live.log`）：`disconnected`、`host [device]`、`[sink]`、`configured`，无外接 DP。
> - **三连补丁演进与验证**（`review-01a291a2\36-verify.log` 显示 `PASS_reverse_and_forward`；`36-pm-build.log` 使用 clang r596125、`live.config: OK` 编译通过 `dp_ctrl.o` 和 `dp_display.o`）：
>   1. `review-01a291a2\36-v2.patch`：
>      - `msm_dp_ctrl_enable_mainlink_clocks()`：补齐 `phy_configure()`、`phy_power_on()`、`dev_pm_opp_set_rate()`、`msm_dp_ctrl_link_clk_enable()` 返回值检查与逐级回滚（OPP 失败调 `phy_power_off()`；link clk 失败调 `dev_pm_opp_set_rate(..., 0)` + `phy_power_off()`）。
>      - `msm_dp_ctrl_on_link()`：检查 `msm_dp_ctrl_core_clk_enable()` 返回值。
>      - `msm_dp_ctrl_on_stream()`：捕获 `msm_dp_ctrl_link_retrain()` 失败，清训练 pattern 并关闭 `pixel_clk`。
>   2. `review-01a291a2\36-after-v2.patch`（**关键演进，与旧版 `dp-ctrl-v2-result.md` 不同**）：
>      - `msm_dp_ctrl_on_stream()` 新增 `err_link:` 标签，统一调用 `msm_dp_ctrl_off()` + `dev_pm_opp_set_rate(ctrl->dev, 0)`。源码注释明确说明原因：`The bridge will skip display_disable() for an unpowered stream.`
>      - `dp_display.c`：`msm_dp_display_enable()` 失败时补 `msm_dp_display_host_phy_exit()` + `hpd_state = ST_DISPLAY_OFF`，不再误发 `ST_CONNECTED`；`post_enable()` 失败时调 `msm_dp_display_disable()` + `ST_DISPLAY_OFF`。
>      - `post_disable` 跳过 `!dp->power_on` 且已处于 `ST_DISPLAY_OFF`/`ST_DISCONNECTED` 的流。
>   3. `review-01a291a2\36-pm.patch`：
>      - `msm_dp_display_host_init()` 改为返回 `int` 并向上传递 `core_clk_enable()` 错误；`msm_dp_pm_runtime_resume()` 检查其返回值。
>      - `atomic_enable` 中 `dp->power_on` 已为真时早退；其余所有失败分支统一走 `out_put:` 调用 `pm_runtime_put_sync()`。
>      - `atomic_post_disable` 改为**仅在 `dp->power_on` 为真时**释放 PM 引用（`Only a successful enable transfers its PM reference here.`）。
>      - `hpd_enable` / `hpd_disable` 用 `msm_dp_display->internal_hpd` 保护，避免重复开关。
> - **隔离主机测试边界**：
>   - `36-test.py`（9 项）与 `36-pm-test.py`（25 项）均为**抽取函数片段 + 硬件桩（stub）的单线程断言测试**。
>   - **不覆盖**：IRQ 并发、真实 `msm_dp_ctrl_off()` 内部硬件路径、eDP、真实 HPD/EDID/断开时序及 4K/音频。
> - **带宽与能力事实**：历史 Pin D 实测为 `rate = 540000`, `num_lanes = 2`（2 lane HBR2），实显 `2560×1440@60`、HPD=1、256 B EDID。**不能**由 EDID 列出 `3840×2160` 推断 4K60 可用。
> 
> ### 3.2 唯一解
> 
> - 以 **`36-v2.patch` → `36-after-v2.patch` → `36-pm.patch`** 三连补丁作为唯一候选基线，合入同源 ACK 6.18.65 内核整编（与 #04/#02 联动检查）。
> - 验收范围严格限定为 **2 lane HBR2（2560×1440@60）** 正反插、失败退场及拔线后内屏恢复；需在有线/无线双路保底、机主在场条件下验证，**禁止无人或带坞状态下主动睡眠、合盖或强制重训**。
> 
> ---
> 
> ## 四、#17 OpenGL ES 与 Vulkan 能力（`vkjson` 返回空）
> 
> ### 4.1 已核实的本地证据与上游机制
> 
> 1. **实机能力差距已找到本地直接记录**
>    - `TB371FC-Kernel-Evolution\aosp17\vendor\lenovo\tb371fc\README.md:108-115`（P0B01 / P1G01）：
>      - OpenGL ES 3.2 / Freedreno FD650（Mesa 25.2.8）：离屏绘制 192 次、3 次回读共 3,145,728 像素零错误。
>      - **Turnip Vulkan 1.3.359**：计算测试 256 次、4 批共 1,048,576 个数值与 CPU 一致。
>      - 系统属性：`ro.opengles.version=196610`、A17 标准 XML 声明 Vulkan 1.3 / 硬件等级 1 / 计算等级 0。
>      - **Android 17 Vulkan Profile 要求 API 1.4.335**，因此 `cmd gpu vkprofiles` 通过 Android 2021/2022 基线但未通过 Android 15/16/17/2025 Profile，属于 **Turnip 1.3.359 与新系统要求之间的真实版本差距**。
> 
> 2. **为何 `cmd gpu vkjson` 返回空仍退出码 `0`（AOSP 上游源码已核实）**
>    - `platform/frameworks/native` 的 `services/gpuservice/GpuService.cpp`：
>      ```cpp
>      status_t cmdVkjson(int out, int /*err*/) {
>          dprintf(out, "%s\n", VkJsonInstanceToJson(VkJsonGetInstance()).c_str());
>          return NO_ERROR;
>      }
>      ```
>    - `cmdVkjson()` **无条件返回 `NO_ERROR`（0）**，即使 `VkJsonGetInstance()` 返回空实例或内部失败也只输出空/最小内容并返回 0。
> 
> 3. **明确证据缺口**
>    - 全目录检索确认：**没有任何** `cmd gpu vkjson` 或 `cmd gpu vkprofiles` 的原始输出日志，也没有 AOSP `gpuservice` / `vkjson` 本地源码（`vkjson` 仅出现在 `queue.json:328-330` 摘要中）。
> 
> ### 4.2 唯一解
> 
> 上机执行**一次只读对照**即可一锤定音：
> 1. 同时抓取 `logcat -d -s vkjson vulkan gpuservice`、`cmd gpu vkprofiles` 与 `cmd gpu vkjson` 原始输出。
> 2. 若镜像内有独立 `vkjson` 测试二进制，直接从 shell 运行对照。
> 3. **唯一判据**：
>    - 独立进程能枚举 FD650/Turnip 而 `cmd gpu vkjson` 为空 → 根因在 **`gpuservice` 进程上下文/SELinux/搜索路径**；
>    - 独立进程同样失败 → 读取 `vkCreateInstance` 首个 `VkResult` 错误码，定位 **Turnip ICD / Vulkan loader / HAL 配置**。
> 4. 禁止伪报版本、禁止改 `ro.hardware.vulkan` 掩盖或回退旧 KGSL。
> 
> ---
> 
> ## 五、#23 内屏 10 位 HDR 输出
> 
> ### 5.1 已核实的断点位置
> 
> 1. **上游解码与元数据已通**（`TB371FC-Kernel-Evolution\aosp17\device\lenovo\tb371fc\venus\README.md` P1V04 段、`incoming-desktop\...\19-24-media\media-hdr-offline-audit.md:29`）：
>    - 非加密 HEVC Main10 BT.2020/PQ 静态 HDR10 解码、P010 输出、30 帧 FFmpeg 哈希一致。
>    - 120 帧元数据切换（1000-nit PQ / BT.709 SDR / 600-nit PQ / 1000-nit PQ）及 SDR 清零通过。
>    - SurfaceFlinger 已收到 `P010` 与 `BT2020_ITU_PQ` 图层。
> 
> 2. **第一处已观测断点在 HWC / Display 能力层**（`queue.json:383`、`handoff-20261219\review-1216\venus-issue.md:45,61`）：
>    - `Mapper` 为 `minigbm`；
>    - `Display` 报告 `supportedHdrTypes=[]`、`hdrOutputType=SDR`、支持色彩模式仅 `0`；
>    - `SurfaceFlinger` 报告 `wide color=0`；
>    - P010/PQ 图层触发 `forceClientComposition=true`（客户端合成）。
> 
> 3. **明确证据缺口**
>    - 全目录检索确认：仓库内**没有** `drm_hwcomposer` 源码/配置、**没有**完整的 `dumpsys display` / `SurfaceFlinger` 原始转储、也**没有**内屏 `nt36523` / DRM connector `max bpc` 属性的实测值。`wide color=0` 仅见于 `queue.json:383` 摘要。
> 
> ### 5.2 唯一解
> 
> 1. 在实机只读采集内屏 DRM connector 属性（`max bpc`、`HDR_OUTPUT_METADATA`、`Colorspace`）以及 HWC 侧 `GetHdrCapabilities` / `GetColorModes` 返回值。
> 2. **唯一分叉判据**：
>    - **若 DRM/面板确认支持 10 bpc / BT.2020**：唯一修复位置在 **`drm_hwcomposer` 的 `HwcDisplay::GetHdrCapabilities()` 与 color mode 上报逻辑**，并配合 `minigbm` 核对 P010 modifier/plane 导出以消除客户端合成。
>    - **若 DRM/面板不支持物理 HDR 扫描输出**：保持 `supportedHdrTypes=[]`，仅走 RenderEngine 客户端色调映射（Tone Mapping），**禁止伪造 `supportedHdrTypes` 或改属性冒充 10 bpc**。
> 
> ---
> 
> ## 六、三轮复核核验记录
> 
> 1. **第一轮（#26 DTS/overlay 核验）**：交叉核对 `base.dts`、`cand-check.dts`、C17 `board.patch`、`0001-camera.patch`、`check.sh`、`field-key-after.log` 与 `boot-health.log`，完整坐实 `pmic@4/led-controller@d300` 残留与重复覆写根因。
> 2. **第二轮（#19 源码逐行核验与自我修正）**：确认 `EncodeComponent.cpp`、`V4L2ComponentStore.cpp`、`V4L2Encoder.cpp` 全部行号无误；**修正**了对 `EncodeInterface.cpp:268` 的建议写法——不可修改非 HEVC 的 `greaterThan(0.)`，也不可把 HEVC 下限写成 `0.`，唯一精确写法为 `hevc ? C2F(mFrameRate, value).inRange(1., 30.) : C2F(mFrameRate, value).greaterThan(0.)`。
> 3. **第三轮（#36 / #17 / #23 全目录复检）**：新增定位 `vendor\lenovo\tb371fc\README.md:108-115` 核实 Turnip 1.3.359 与 A17 1.4.335 差距；确认 `36-v2 → 36-after-v2 → 36-pm` 补丁链无新增漏洞；确认仓库内不存在 `vkjson` / `drm_hwcomposer` / `max bpc` 原始设备日志，杜绝无依据推测。
> 
> ---
> 
> ## 七、#33 USB 3.x 直连仍运行在 USB 2.0（十轮复核结论）
> 
> ### 7.1 已排除项与实锤证据链
> 
> 1. **PC 主机端口已 100% 排除**（`native35-01a291a2-r3\33-host-otherport.log`、`33-host-otherport-good.log`、`33-host-otherport-rev.log`）：
>    - 正向与反向均显示：
>      ```text
>      port 3 user_connectable True type-C False companion 23 port protocols 1.1,2.0 status 1
>      target PID 4ee7 bcdUSB=0210 speed=High SS-active=False SS-capable=True SSP-active=False SSP-capable=True
>      companion port 23 USB3 True operating SS False maps back to 3
>      same hub reciprocal mapping True
>      ```
>    - `port 3`（USB 2.0）与 `port 23`（USB 3.x）在同一根集线器上互为配对通道，**不是**插错 USB 2.0 口。`33-host-map.log` 亦确认 26 个逻辑端口存在完整双向映射。
> 
> 2. **平板端 `DWC3` 控制器目标速率与描述符已 100% 就绪**（`33-android-otherport-good.log`、`33-android-otherport-rev.log`、`33-trace1.log`）：
>    - 正反插均配置为 `max_speed=super-speed-plus`、`bcdUSB=0x0210`、`GUSB3PIPECTL(0)=0x030e1002`、`GUSB2PHYCFG(0)=0x00102400`。
>    - 反向拔插抓包（`33-trace1.log`）：
>      - `1202.359783`：`dwc3_writel: offset c700 (DCFG) value 00e00905`（低 3 位 `DEVSPD=5`，即 **SuperSpeed Plus 10Gbps**）
>      - `1202.361089`：`dwc3_writel: offset c2c0 (GUSB3PIPECTL) value 030e1002`
>      - `1202.361094`：`dwc3_writel: offset c704 (DCTL) value 8cf00000`（`RUN/STOP=1`）
>      - `1202.475070`：`dwc3_event (00030601): Suspend [U3]` → `1202.569203`: `Reset [U0]` → `1202.624235`: `Connection Done [U0]` → `1202.657525`: `DCFG = 00e0090d`。
>    - 含义：软件确实以 SSP 启动，但硬件在 `U3` / `Reset` 后未能完成 SuperSpeed 链路训练，最终以 `high-speed` 完成枚举（`bcdUSB=0210`、`SS-active=False`）。
> 
> 3. **`PIPE` 时钟拓扑正常，排除断钟假象**（`33-pipe.log`）：
>    - `gcc_usb3_prim_phy_pipe_clk`：`enable_count=1, prepare_count=1, rate=0`（GCC gate 节点本身不报告速率）；
>    - `88e8000.phy::pipe_clk`：标称速率 `125000000`（125 MHz）。
> 
> 4. **`PS5169` Redriver 切换指令正确，但存在明确的 DT 配置缺口**（对照上游 `drivers/usb/typec/mux/ps5169.c` `[PATCH v3 2/2]`）：
>    - 寄存器定义（上游源码 `patchew.org/linux/20260810-ps5169-bup-v3-0-a2178b2834d7@proton.me`）：
>      - `0x40`（`PS5169_CONFIG_REG`）：`BIT(7)=0x80`（BASE）、`BIT(6)=0x40`（USB3_EN）、`BIT(5)=0x20`（DP_EN）、`BIT(4)=0x10`（REVERSE）
>      - `0x8d` / `0x90`（`USB_RX1/RX2_LFPS_REG`）：`BIT(0)=0x01`（50Ω LFPS 端接）
>    - 实机 `33-trace1.log` 抓到的写入序列：
>      - 拔线：`[40-c0]` → `[40-80]`、`[8d-00]`、`[90-00]`（正确关闭 USB3 与 50Ω 端接）
>      - 反插：`[40-80]` → **`[40-d0]`**（`0x80|0x40|0x10`，正确开启 USB3 + REVERSE）→ **`[8d-01]`**、**`[90-01]`**（正确开启 RX1/RX2 50Ω 端接）
>    - **真实内核告警（`33-usb-rev.log:22-26`）**：
>      ```text
>      [    3.417416] ps5169 9-0028: supply vcc not found, using dummy regulator
>      [    3.418838] ps5169 9-0028: Found PS5169 with chip revision 0x000a
>      [    3.418845] ps5169 9-0028: Missing parade,dp-eq-db property
>      [    3.418850] ps5169 9-0028: Missing parade,usb-rx-eq-db property
>      [    3.418855] ps5169 9-0028: Missing parade,usb-tx-eq-db property
>      ```
>    - **机理**：在上游 `ps5169_eq_from_dt()` 与 `ps5169_init()` 中，缺失 `parade,*-eq-db` 会将对应 level 置为 `U32_MAX`，从而**完全跳过** USB RX EQ（`0x51/0x77/0x54/0x78`）、USB TX EQ（`0x50/0x5d/0x54`）与 DP EQ（`0x52/0x5e`）的写入，芯片仅停留在上电默认值；同时 `vcc` 使用了 `dummy regulator`。
> 
> 5. **与历史主机模式事实的交叉印证**（`handoff-20261219\review-1216\usb-issue.md:31`）：
>    - 平板作 **host 访问扩展坞 Hub** 时曾跑到 **10 Gb/s**，说明 SoC/QMP PHY 与 PS5169 基本高速通路**未损坏**；而**直连电脑**在 Bootloader 和 Android 两个完全不同的软件栈下都退化为 `high-speed`，精准锁定在**“直连线材信号完整性/缺 SS 线对”或“PS5169 缺失 EQ 补偿（`usb-rx/tx-eq-db`）及 `vcc-supply` 虚空建模”**。
> 
> ### 7.2 唯一解
> 
> 1. **零刷机成本第一步（必须先做，唯一能一锤区分线材 vs. 板端）**：
>    - 使用一根**已在其他设备上实测跑通 USB 3.x（5Gbps 或 10Gbps）的已知好数据线**，直连 PC 配对口（#3/#23），正反各插一次并同时读 Windows `operating SS` 与平板 `DSTS`/`current_speed`。
> 2. **若换已知好线后仍为 `High`（唯一板级修复位置）**：
>    - 在板级 DTS 的 `ps5169@28` 节点补齐原厂/实板对应的 **`vcc-supply`** 与 **`parade,usb-rx-eq-db`、`parade,usb-tx-eq-db`**（以及 `parade,dp-eq-db`），消除 `dummy regulator` 与 `Missing parade,*-eq-db` 告警后重新测正反插直连 SS/SSP 训练。
> 3. **禁止无效动作**：不要再改 `DCFG`/`bcdUSB` 描述符或重复查 Windows 配对端口；也不要伪造 `current_speed` 上报。
> 
> ---
> 
> ## 八、#08D 拔线长休眠后的无线调试离线 & 睡中接线漏识别（十轮复核结论）
> 
> ### 8.1 结论 A：为何“默认会断 Wi-Fi，临时保住关联后 ~1 分钟无线调试仍离线，亮屏恢复”
> 
> 1. **默认关闭 WoWLAN 时，内核会主动发 `DEAUTH_LEAVING` 断网**（`08d-early-kernel.log`）：
>    - 进入 `PM: suspend entry (s2idle)` 后仅 **0.073 秒**，内核主动打印：
>      ```text
>      [  204.073955] wlan0: deauthenticating from [radio] by local choice (Reason: 3=DEAUTH_LEAVING)
>      ```
>    - 这是 `WoWLAN is disabled` 时的 mac80211/ath11k 正常默认行为。
> 
> 2. **临时开启 WoWLAN 确实 100% 保住了 Wi-Fi 关联与 IPv4**（交叉核对 `08d-before.log` → `08d-test1-tls.log` → `08d-trial1-late.log` → `08d-afterstation.log` → `08d-afterawake.log` → `08d-postwake1.log` → `08d-restored.log`）：
>    - 全程指标保持零恶化：`deauth_count=1`、`assoc_count=2`、`fw_boots=2`、`wow_fail=0`、`carrier_changes=4`、`link=up`、`ipv4=1`、`route=1`。
>    - **排除**了“Wi-Fi 固件崩溃（RDDM）或射频断连”假说。
> 
> 3. **为何保住了 Wi-Fi 关联，无线调试仍在 ~1 分钟后离线、亮屏立刻恢复**：
>    - **直接原因 1（s2idle 冻结用户态 `adbd`）**：进入 `mWakefulness=Asleep` 后系统持续执行 `s2idle`（`suspend` 计数从 `1` 增至 `31`，`fail=3`）。挂起期间用户态 `adbd` 被冻结，无法响应主机 TLS 心跳/新连接；`08d-station-reconnect.log` 实锤记录了 **`Matching previously verified TLS advertisement`** 紧接 **`connection not acknowledged`**——即 mDNS 记录仍可见，但 `adbd` TLS TCP 握手无人应答。亮屏（`Awake`）解冻用户空间后立即恢复。
>    - **直接原因 2（伴生 `IRQ 193, PCIe PME` 约 5.37 秒周期唤醒风暴）**（`08d-wake-hints.log:5-14`）：
>      - 在开启 WoWLAN 进入 `s2idle` 后，连续 10 次准周期唤醒（间隔 **5.34–5.41s，均值 5.37s**）：
>        `2312.84 → 2318.18 → 2323.57 → 2328.94 → 2334.32 → 2339.73 → 2345.07 → 2350.48 → 2355.82 → 2361.20`（`2366.57` 为电源键唤醒）。
>      - 对应中断线：`193: ... GICv3 181 Level PCIe PME, aerdrv, PCIe bwctrl`。
>      - 说明即使在临时 WoWLAN 试验中，PCIe/ath11k 也没有稳定留在安静的深睡状态，而是在每 ~5.37s 短暂唤醒约 0.4s 后又立即睡回 `s2idle`——既耗电，又无法在任意时刻稳定响应无线调试连接。
> 
> ### 8.2 结论 B：睡中接线漏识别一次的铁证根因（`08d-unseen.log`）
> 
> - **原始现场对比**（`08d-unseen.log` vs. `33-cable-sameface.log` / `33-cable-change.log` / `08d-after-pc.log`）：
>   - 在 `2026-12-20T19:46:21`（`uptime_s=3188.66`），软件层全部报告“未插线”：
>     - `orientation=unknown`、`state=not attached`、`online=0`、`USB powered: false`。
>   - **但同一时刻的 PMIC 硬件寄存器实锤已经物理插线（反插）**：
>     - `1307: 01`（VBUS/USB 存在；拔线状态为 `00`）
>     - `1308: 01`（APSD/状态置位；拔线状态为 `00`）
>     - `150b: 2b`（CC 反插连接态；正向为 `29`，拔线为 `00`/`02`）
>   - 亮屏后拔插一次（`08d-after-pc.log`），三个 PMIC Type-C 中断计数同步跳变 +2：
>     - `234 (cc-state-change)`: `21 → 23`
>     - `236 (vbus-change)`: `19 → 21`
>     - `237 (attach-detach)`: `21 → 23`
> - **唯一结论**：硬件 PMIC 已检测到真实 VBUS 与 CC 电平，**漏识别发生于 `qcom_pmic_typec`（`pm8150b-typec`）在 `s2idle` 休眠/唤醒过程中的边沿中断丢失或状态未重读同步**，导致 TCPM 停留在陈旧的 `unknown` / `not attached` 状态。
> 
> ### 8.3 唯一解
> 
> 1. **无线调试与 WoWLAN（#08D 主问题）**：
>    - 临时 `iw phy phy0 wowlan enable ...` 仅证明了“保关联可行”，**不能**直接作为正式方案固化（因为伴随 `IRQ 193 PCIe PME` 5.37s 唤醒风暴，且 `s2idle` 冻结 `adbd` 仍会导致约 1 分钟后调试离线）。
>    - 正式修复顺序：
>      1. 先定位 **`IRQ 193 (PCIe PME)` 每 5.37s 触发源**（核对 QCA6390/ath11k PCIe ASPM、PME wakeup 与 `pm_system_irq_wakeup`）；
>      2. 若目标是“拔线深睡期间仍保持 Wi-Fi 关联且不掉调试”，则需在 **Wi-Fi 框架层配置默认 WoWLAN 策略（或按需）**，并明确接受：Android 标准设计在 `s2idle` 冻结 `adbd` 时，除非设备处于唤醒态或由匹配的唤醒包及时唤醒，`adb` 离线属预期物理行为——**禁止用定时保活或关睡掩盖**。
> 2. **睡中接线漏识别（`pm8150b-typec`）**：
>    - 唯一修复审查位置在 **`drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c`**：
>      - 核对 `cc-state-change`、`vbus-change`、`attach-detach` 三个 IRQ 在 `s2idle` 期间是否均正确配置 `enable_irq_wake()`；
>      - 在驱动 `resume` 路径（及必要时的 IRQ 同步路径）主动重读 PMIC `1307`/`1308`/`150b` 并通知 TCPM 更新 `orientation` / `vbus` / `attached` 状态，消除“硬件已插线、软件停在 `not attached`”的失步。
>    - 附注：上游 `qcom_pmic_typec_port.c` 已知存在 `cc_debounce_dwork` 卸载竞态（CVE-2026-90027，改用 `disable_delayed_work_sync()`），审查该文件时可一并核对本机是否已包含修复。
> 
> ---
> 
> ## 九、十轮复核核验记录（#33 与 #08D）
> 
> | 轮次 | 复核对象 | 核验内容与结论 |
> |---|---|---|
> | 1 | #33 PC 端口 | 交叉核对 `33-host-otherport.log`、`33-host-otherport-good.log`、`33-host-otherport-rev.log`、`33-host-map.log`，确认 #3 ↔ #23 同 hub 双向映射，彻底排除插错口。 |
> | 2 | #33 DWC3 状态机 | 核对 `33-android-otherport-good.log`、`33-android-otherport-rev.log`、`33-trace1.log`，确认 `DCFG=0x00e00905`（SSP）→ `U3`/`Reset` → `Connection Done` → `DCFG=0x00e0090d`、`high-speed`、`bcdUSB=0210`。 |
> | 3 | #33 PIPE 时钟 | 核对 `33-pipe.log`，确认 `gcc_usb3_prim_phy_pipe_clk` enable/prepare 均为 1，`88e8000.phy::pipe_clk` 为 125 MHz，排除断钟。 |
> | 4 | #33 PS5169 写入 | 对比上游 `ps5169.c` `[PATCH v3 2/2]` 与 `33-trace1.log`，确认 `0x40=0xd0`（BASE+USB3_EN+REVERSE）及 `0x8d=0x01`/`0x90=0x01`（50Ω LFPS 端接）完全正确。 |
> | 5 | #33 PS5169 缺口 | 核对 `33-usb-rev.log:22-26` 与上游 `ps5169_eq_from_dt()`/`ps5169_init()`，坐实缺失 `parade,usb-rx/tx-eq-db`（跳过 EQ 写入）及 `vcc` 走 `dummy regulator`，并与历史 host 坞 10Gbps 交叉锁定线材/EQ 双嫌疑。 |
> | 6 | #08D 默认断网 | 核对 `08d-early-kernel.log`，确认关闭 WoWLAN 时 s2idle 后 0.073s 即触发 `Reason: 3=DEAUTH_LEAVING`。 |
> | 7 | #08D 保关联证据 | 逐份比对 `08d-before.log` 至 `08d-restored.log`，确认全程 `deauth_count=1`、`assoc_count=2`、`fw_boots=2`、`wow_fail=0`、`ipv4=1`、`route=1`，排除固件崩溃。 |
> | 8 | #08D 调试离线 | 核对 `08d-station-reconnect.log`（`connection not acknowledged`）与 `08d-trial1-late.log`（`suspend=10`、`Asleep`），确认 s2idle 冻结 `adbd` 导致 TLS 无 ACK、亮屏解冻恢复。 |
> | 9 | #08D 唤醒风暴 | 核对 `08d-wake-hints.log:5-14`，逐项计算 10 次 `IRQ 193 (PCIe PME)` 间隔为 5.34–5.41s（均值 5.37s），确认存在周期性 PME 唤醒。 |
> | 10 | #08D 漏识别铁证 | 核对 `08d-unseen.log`（`1307=01, 1308=01, 150b=2b` vs. `unknown`/`not attached`/`online=0`）并对照 `33-cable-sameface.log` 及 `08d-after-pc.log`（IRQ 234/236/237 各 +2），坐实 `qcom_pmic_typec` 在 s2idle 失步/漏唤醒。 |

</details>
