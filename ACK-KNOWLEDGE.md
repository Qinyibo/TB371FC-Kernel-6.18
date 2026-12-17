# ACK 项目知识库（TB371FC ACK 6.18.65 显示链路）

> 这是**已核实的技术事实集**。读这一份就不需要再去 grep 源码树或翻历史日志。
> 每完成一轮实验，往文件末尾「轮次记录」追加一行，并把新的确定事实补进对应章节。

---

## 1. 环境常量（固定，不要每次去核实）

| 项 | 值 |
|---|---|
| ACK 工作树 | `/var/tmp/ack-61865-build`（`src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a`、`out/`） |
| 工具链 | `PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH`，`ARCH=arm64 LLVM=1 LLVM_IAS=1` |
| 编译 | `make O=/var/tmp/ack-61865-build/out -j16 Image`（增量约 2 分钟） |
| 内核版本串 | `6.18.65-tb371fc-android16-firststage` |
| 打包脚本 | `pack-test.sh <tag> <src-payload>`（在 `work/offline/wt-evidence-dpu/`） |
| 上机 | `powershell D:\capture\run-test-082.ps1 -Tag test-<NNN> -Recovery <img> -Reboot` |
| 采集 | `D:\capture\test-<NNN>\console-cdc.txt`（主）、`android-logcat.txt`、`kernel-kmsg.txt`、`events.jsonl` |
| adb | `E:\android-sdk\platform-tools\adb.exe`，端口 **5038**，`ADB_LIBUSB=1` |
| fastboot | `E:\android-sdk\platform-tools\fastboot.exe` |
| 设备 | <DEVICE-SERIAL> / spinel / slot a / unlocked |
| git | Windows 侧 git 2.56 + FlClash `127.0.0.1:7890`；worktree `work/offline/wt-review`；分支 `review/offline-round1`；最新 `bc9334a` |

**WSL 出网限制**：WSL 直连 GitHub 不通、也无代理。要走 Windows 侧 git。

---

## 2. 启动架构（两阶段，理解这个才能看懂日志）

1. **阶段一**：OEM recovery_a（Android 4.19 内核 `4.19.325-perf+-recovery-kexec`）→ 显示引导信息 → 主机发 `TB371FC-LINUX618` 触发串 → `kexec` 载入我们的 6.18.
2. **阶段二**：6.18 启动我们的 initramfs → 挂 TF 卡（`/dev/tb371fc-sd-partition`，只读）→ RAM 展开 system/vendor/data → 挂载 → `switch_root` 进 Android。
3. 阶段二**内核 console 走 `console=ttyGS0`（USB CDC）**，gadget 由 initramfs 的 `/init` 建立，**所以 6.18 的前 ~2.9 秒日志在 CDC 上看不到**。要早期日志只能用 initramfs 里回放 dmesg，或把动作延后到 gadget 起来之后。

**关键参数**：`tb371fc_dsi_delay_ms=180000` 让 DSI probe 延迟到 ADB 起来后才释放（否则早期崩溃无法取证）。

---

## 3. 七项已固化修复（继承，不许回退）

### 106 — A650 固件内置
- 现象：`msm_dpu ... [drm:adreno_request_fw] *ERROR* failed to load a650_sqe.fw`
- 原因：内核 `firmware_class.path` 为空只找 `/lib/firmware`，而 initramfs 把固件放在 `qcom/` 子目录、switch_root 后又整个消失
- 修法：`CONFIG_EXTRA_FIRMWARE` 把 5 个文件编进内核
  - `a650_sqe.fw`（sha `c863ceac…`，094 验证版本，**不要用 vendor 的 b4c27420**）
  - `a650_gmu.bin`（`df79fa84…`）
  - `qcom/sm8250/lenovo/tb371fc/a650_zap.{mdt,b00,b01,b02}`
  - `CONFIG_EXTRA_FIRMWARE_DIR=/var/tmp/ack-61865-build/fw-embedded`
- DTB 的 `zap-shader firmware-name` **保持设备专属路径，不要改**

### 109 — 显示 DMA 接管（核心修复）
- 现象：显示 SMMU translation fault，IOVA 落在 bootloader `framebuffer@9c000000`（0x9c000000–0x9c78c000）窗口内，`iova_to_phys=0`，域建立后 **0.8 ms** 就炸
- 原因：bootloader 遗留扫描输出没停就切了显示 SMMU 上下文
- 修法：`dpu_kms_hw_init()` 内、`_dpu_kms_mmu_init()` **之前**调用 `dpu_kms_halt_legacy_scanout()`：
  1. 按 catalog 遍历 INTF（`cat->intf[i].type != INTF_NONE`）→ `dpu_hw_intf_init()` → `enable_timing(intf, 0)` → `drmm_kfree`
  2. 遍历 CTL → `dpu_hw_ctl_init()` → 有界轮询 `get_pending_flush()` 清零 → `reset(ctl)` → 复查 pending → `drmm_kfree`
  3. 有残留 pending 返回 `-EBUSY`（探针失败，绝不带旧 DMA 切域）
- 效果：**SMMU fault 20+ → 0**

### 110 — DSI 返回值传播
`msm_dsi_host_xfer_prepare()`（dsi_host.c:2159 附近）三处返回值原来被丢弃，现全部检查：
`pm_runtime_get_sync`（失败 `pm_runtime_put_noidle` 后返回）、`link_clk_set_rate`、`link_clk_enable`（失败走 `err_pm_put:` → `pm_runtime_put`）。
**实测：这三条失败路径从未触发** → 排除电源/时钟准备失败。

### 113 — 托管内存释放（修掉一个隐藏 Oops）
- 现象：`dpu_rm_init` 里 kmalloc 崩在 `0x101`，完整栈：`drmm_kmalloc ← dpu_hw_ctl_init ← dpu_rm_init ← dpu_kms_hw_init`，只在 deferred_probe 工作队列里，看起来"偶发"
- 原因：`dpu_hw_intf_init()` / `dpu_hw_ctl_init()` 用 **`drmm_kzalloc`**（DRM 设备托管），109 的接管函数却用 **`kfree()`** 释放 → SLUB freelist 损坏 → 延迟到下一次分配才崩
- 修法：改 **`drmm_kfree(dev, …)`** + `IS_ERR_OR_NULL` 判空 + `#include <drm/drm_managed.h>`
- 规则：**drmm_* 分配的只能用 drmm_kfree；kzalloc 分配的只能用 kfree。两者混用必炸**

### 119 — `drivers/clk/clk.c` `clk_dev_has_clk_sync_state()` 根因修复（彻底打通 PLL0 与 DSI）
- 现象：ACK 6.18.65 上每次 modeset 报 `disp_cc_mdss_pclk0/1_clk_src: rcg didn't update`，`dsi_pll_7nm_vco_prepare()` 从不被调用，PHY0 维持 `pll_ctrl=0x0, locked=0, clken=0, rbuf=0x0`，导致 DSI 命令 `-110` 与 DPU `vblank timeout`
- 根因：`dispcc-sm8250` 同时注册时钟和 GDSC（genpd），ACK `drivers/pmdomain/core.c:2762` 自动注入 `dev->driver->sync_state = genpd_sync_state`。`drivers/clk/clk.c` 的 `clk_core_hold_state()` 仅检查 `dev_has_sync_state()` 误判为真，开机早期对 boot-enabled 的 `dispcc` 时钟调用 `clk_core_prepare_enable()` 连带抬高 `dsi0vco_clk->prepare_count`；因 `genpd_sync_state` 永不调用 `clk_sync_state()`，引用计数永久泄漏。待 `dsi_7nm_phy_enable()` 复位清零 `CMN_PLL_CNTRL` 后，后续 `clk_prepare_enable()` 跳过 `vco_prepare()` 导致 PLL0 永不启振
- 修法：`drivers/clk/clk.c` 增加 `clk_dev_has_clk_sync_state()`（严格检查 `drv->sync_state == clk_sync_state`），替换三处 `dev_has_sync_state(core->dev)`
- 效果（test-119，Image `04601ea4…`，recovery `76ae9f12…`）：RCG 告警 4→0，`vco_prepare` 0→4（`locked=1, pll_ctrl=0x1, clken=1, rbuf=0x1`），`TB371FC_IRQIN`/`dma_done=1` 0→16，DSI `-110` 12+→0，`vblank timeout` 4+→0，`msmdrmfb` 注册，SurfaceFlinger + `drmhwc` + `BootAnimation` 以 16.6 ms 正常翻页送显，SMMU fault 0

### 120 — 移植 `CONFIG_MEMFD_ASHMEM_SHIM=y`（修复 `SystemServer` ashmem 崩溃）
- 现象：`SystemServer` 启动即崩 `java.lang.RuntimeException: Failed to create ashmem: No such file or directory`（`ApplicationSharedMemory.nativeCreate`），因 ACK 6.18.65 树未启用 Rust `CONFIG_ASHMEM` 且未接入 `MEMFD_ASHMEM_SHIM`
- 修法：引入 `mm/memfd-ashmem-shim.{c,h}` 与 `mm/memfd-ashmem-shim-internal.h`，在 `mm/Kconfig` 新增 `CONFIG_MEMFD_ASHMEM_SHIM=y`，在 `mm/shmem.c` 挂载 `memfd_ashmem_shim_ioctl` / `memfd_ashmem_shim_compat_ioctl`，同时清理 `msm_fb.c` (`TB371FC_FB`) 与 `dpu_hw_sspp.c` (`TB371FC_SSPP`) 每帧刷屏日志
- 效果（test-120，Image `173c842c…`，recovery `ac647ad3…`）：`Failed to create ashmem=0`、`FATAL EXCEPTION=0`，`SystemServer` 顺利推进到 `LightsService` / `DisplayManagerService` / `PackageManagerService`

---

## 4. 当前唯一卡点（至 `test-128-maxcpus4`）：`SystemServer` 触发的全核静默硬锁死

详细取证与完整时间线见 [44-2026-12-01-TEST-119-TO-128-FREEZE-ISOLATION.md](docs/PORTING/44-2026-12-01-TEST-119-TO-128-FREEZE-ISOLATION.md)。

- **已 100% 打通并排除的部分**：
  1. **显示链路 / DPU / DSI / PHY0 / PLL0 / NT36532 / ktz8866**：60Hz VFP 与 120Hz DSC 静态扫描（`122-staticfb` 存活至 `348s+`）与 60Hz 全速合成翻页（`125-nozygote` 跑满 `636s+`、`commit=54230 fdone=27292 fdt=0`）均零异常、零黑屏。
  2. **Adreno 650 (`FD650` + `a6xx_gmu`) / `SurfaceFlinger` / `drm_hwcomposer` / `BootAnimation` / `ashmem`**：无 `zygote` 时全程 60.0 FPS 稳定运行超 10 分钟；SoC 温度仅 `30–36°C`，可用内存 `5.4 GB`。
  3. **并发存储 I/O（`sdhci-msm` + `loop`）**：`126-live` 实测 8 路并发读 + `16MB fsync`（`232 MB/s`）与 60 FPS 动画并行全程无锁死。
  4. **排除 `enc33` / `msm_disp_snapshot` 首因 / `zygote onrestart` / 大核集群 `cpu4–7`**：`124-nobootanim`、`127-clean-zygote`、`128-maxcpus4` 均在 **零 `enc33 frame done timeout`、零 `TB371FC_SNAP`** 下发生完全相同的静默硬锁死；`128-maxcpus4` 仅启用 `cpu0–3` 仍于 `198.7s` 锁死。
- **当前唯一硬锁死特征**：
  - 仅在 `zygote` 拉起 `system_server` 后触发（不拉 `zygote` 永久存活；`126 E2` 中首个 `system_server` 卡等 `IPower/default` 的 `73s+` 内也不死）。
  - 发生时所有在线 CPU **瞬时全部停摆**，约 `28–30s` 内无任何 `NMI`/`arm-pmu` hardlockup/`softlockup`/`RCU`/`wdt_bark`/`TB371FC_HB` 输出（但此前 `126 E2` Watchdog 查杀已证明 `NMI backtrace` 本身可工作），直至 APSS WDT 硬件咬死拉低 `PS_HOLD`（4.19 `qpnp-power-on` 已核实）重启回 `<DEVICE-SERIAL>` Fastboot。
  - 待排查方向（Control H 候选）：`maxcpus=1`（区分跨核 SMP/IPI/CSD vs 单核总线/硬件锁死）、清理遗留高侵入诊断 cmdline（`cpuidle.off=1 cpufreq.off=1 nohz=off csdlock_debug=1 trace_event=ipi:...,csd:...`、`audit=0`）、追踪 `SystemServer` 初始化阶段的 Binder / HAL / sysfs / ioctl 调用。

### 历史记录：DSI 命令完成事件排查档案（113–115）

### 现象（113 实测）
```
DMATX pre  len=8 ctrl=0x1f7 st0=0x0 intr=0x2010002 clk=0x23f
DMATX post ret=-110 ctrl=0x1f7 st0=0x0 intr=0x2010002
DSIXFER tx type=0x39 len=2 ... ret=-110
panel-novatek-nt36523 ae94000.dsi.0: failed to initialize panel: -110
TB371FC_IRQIN = 0
```
每条命令都精确等满 **200 ms** 才返回。

### 寄存器解码（已核对 ACK 的 dsi.xml）
`INTR_CTRL = 0x2010002`：
- bit1 = `MASK_CMD_DMA_DONE`（中断已使能）
- bit16 = `VIDEO_DONE`
- bit25 = `MASK_ERROR`
- **bit0 = `CMD_DMA_DONE` = 0** ← 关键：**完成事件根本没发生**，不是中断没送达

`ctrl=0x1f7`：ENABLE + CMD_MODE_EN 都置上；`clk=0x23f`：byte/escape/DSI/PCLK 全开；`st0=0x0`：无错误位。

### 已排除的假设
| 假设 | 结论 |
|---|---|
| 电源/时钟准备失败 | 排除（110 的三条失败路径从未触发） |
| `BLOCK_DMA_WITHIN_FRAME` 帧内阻塞 | 排除（114：`saved=0x80001004` 说明 bit12 确实置位，清掉后回读 `0x80000004` 生效，命令**仍 -110**） |
| 中断分发故障 | 排除（bit0 本身为 0，是完成事件缺失，不是送达问题） |

### 代码路径（dsi_host.c）
- `dsi_cmds2buf_tx()` → `dsi_cmd_dma_add()` 组包 → `dsi_cmd_dma_tx()`
- `dsi_cmd_dma_tx()`：`dma_base_get()` → `reinit_completion(&dma_comp)` → **`dsi_wait4video_eng_busy()`** → `msm_dsi_manager_cmd_xfer_trigger(id, dma_base, len)` → `wait_for_completion_timeout(200ms)`
- `TRIG_CTRL` 编程在 dsi_host.c:879-886：`TE | MDP_TRIGGER(TRIGGER_NONE) | DMA_TRIGGER(TRIGGER_SW) | STREAM(channel)`，条件性加 `BLOCK_DMA_WITHIN_FRAME`
- DMA 地址/长度：`REG_DSI_DMA_BASE` / `REG_DSI_DMA_LEN`（dsi_host.c:2426-2427 写入）
- IRQ handler：`dsi_host_irq()`（dsi_host.c:1702），读 `REG_DSI_INTR_CTRL` 后**立即写回清除**，再按 `DSI_IRQ_CMD_DMA_DONE` 调 `complete(&dma_comp)`

### 下一步（115）要查的
1. **PLL0 实际锁定**：`CLK_STATUS(0x11c)` 的 `PLL_UNLOCKED` 位。**bonded DSI 模式下 PLL0 驱动双链路，不要要求从属 PLL1 独立锁定**
2. PHY0/1 的 usecase 计数与时钟源选择、全局时钟输出
3. 双侧 `CLK_STATUS` / `LANE_STATUS` / `LANE_CTRL` / `CMD_DMA_CTRL`
4. 触发侧：`msm_dsi_manager_cmd_xfer_trigger()` 在 bonded 模式下触发哪几路、主从是否一致
5. 触发后短窗 `STATUS0` 的 BUSY 变化（判断 DMA 是否进入执行）
6. FIFO / PHY(`DLN0_PHY_ERR`) / ACK / hw timeout 错误寄存器

**注意**：`DMA_LEN` 从 0x84→0x8 只证明软件写入生效，**不能证明 DMA 执行成功**。

### 115 — 双链路取证实测（115b，已核实）
补丁：dsi_host.c 加 `TB371FC_D115/PHY/RATE` 打印（触发前、触发后 0/50/100/150 µs 四次采样、等待后各一次），dsi_phy_7nm.c 加 `tb371fc_phy_dump()`，dsi_phy.c 登记 `tb371fc_phy_map[]`。

| 寄存器 | 实测值 | 解读 |
|---|---|---|
| id | **1**（全部命令） | 面板命令只走 **DSI1 从链路**，全程无 id=0 的 xfer |
| CTRL | 0x1f7 | ENABLE+VID_MODE_EN+CMD_MODE_EN+CLK_EN 都在 |
| STATUS0 | **0x0**（触发后 4 次采样恒 0） | `CMD_MODE_DMA_BUSY(bit1)` 从未置起 → **DMA 引擎完全没启动** |
| CLK_CTRL | 0x23f | byte/esc/dsi/pclk 全部请求开 |
| CLK_STATUS | **0x6343** | AHBM/AHBS/BYTECLK/ESCCLK/PCLK 均 active，**bit16 PLL_UNLOCKED=0** |
| LANE_CTRL | 0x10000000 | CLKLN_HS_FORCE_REQUEST |
| CMD_DMA_CTRL | 0x14000000 | FROM_FRAME_BUFFER｜LOW_POWER，**BROADCAST_EN(bit31) 未置** |
| FIFO_STATUS | 0x11111310 | RD/WR watermark 置位 |
| TRIG_CTRL | 0x80001004 | bit12 BLOCK_DMA_WITHIN_FRAME 仍在（114 已证伪） |
| **TRIG_DMA** | **0x1 恒不变（pre 就是 1）** | **触发位从未被硬件消费/自清** ← 最关键 |
| DMA_BASE / LEN | 0x2000 / 8→4 正常变化 | 软件写入生效 |
| TIMEOUT / ACK_ERR / DLN0_PHY_ERR | 0 / 0 / 0x88888 | 无硬件超时、无 ACK 错 |
| PHY_RESET / RESET | 0 / 0 | 未处于复位 |
| **PHY1** | usecase=**2(SLAVE)**, STATUS_ONE=0x22, **pll_locked=0**, CMN_CTRL_0=0x4e, CLK_CFG0=0, CLK_CFG1=0 | CMN_CTRL_0 bit5 `PLL_SHUTDOWNB`=0 → **从 PHY 自身 PLL 关断（bonded 下属正常）** |

**由此确立的因果链**：命令在从链路 DSI1 上发起 → 从链路字节时钟依赖主链路 PLL0 → DMA 引擎不启动（STATUS0 无 BUSY）→ TRIG_DMA 悬置为 1 → 永不完成 → 200 ms 超时。
**取证缺口**：本轮只转了调用方（id=1）的 PHY，**PHY0/DSI0 从未被打印**，主链路是否使能、PLL0 是否锁定仍未知 —— 这是 116 的第一件事。

---

## 5. 关键结论与教训

1. **SMMU 故障 ≠ DSI 故障**：DSI 的 -110 曾是 SMMU 故障的下游后果；修掉 SMMU 后才看到真正的 DSI 卡点。
2. **看 Oops 必须看完整 Call trace**：`ftrace_dump_on_oops` 会用 ftrace 环形缓冲淹没调用栈（曾把栈冲到 6 万行后被控制台截断）。cmdline 已去掉。
3. **托管 vs 普通分配不能混**（113 的教训）。
4. **早期日志不可见**是这套架构的固有限制，取证要么延后动作、要么在 initramfs 回放 dmesg。
5. **不要用"偶发"解释崩溃**：延迟发作的堆破坏看起来就是偶发。

---

## 6. 硬约束（用户红线）

禁止：延长超时、屏蔽 Oops/fault、伪造 completion、关 IOMMU、改 SID/DTB、跳过面板初始化、碰实体 UFS、回退旧内核。
必须保留：关键分区保护、实体 UFS 只读、Fastboot 回退。

---

## 7. 轮次记录（追加在这里）

| 轮次 | 改动 | 结果 |
|---|---|---|
| 105 | dsi_get_config 查 PM 返回值 + DSI 延迟 180 s | 8.6 s 复位消失；185 s DRM card0/renderD128 注册，SF/allocator/composer/bootanim 同时起来 |
| 106 | 内置 A650 固件 | 固件加载失败消失 |
| 108 | 加 KMSVM/FB/DSITX/SSPP/SMMU 标记 | 抓到 SMMU fault 在域建立后 0.8 ms，IOVA 在 bootloader fb 窗口内 |
| 109 | 停遗留扫描输出再切域 | SMMU fault 20+ → 0 |
| 110 | DSI 三处返回值传播 | 失败路径从未触发 → 排除电源/时钟 |
| 113 | kfree → drmm_kfree | Oops 消失，dpu_rm_init 通过 |
| 114 | 清 BLOCK_DMA_WITHIN_FRAME | 无效，已撤销 |
| 115 | 双链路取证（PLL/PHY/触发窗口；延迟参数 180s→30s 仅为一轮内采到日志） | 命令只走 DSI1；STATUS0 恒 0（DMA 未启动）；TRIG_DMA 悬置 1；PHY1=SLAVE、自身 PLL 关断。主链路 PHY0/DSI0 未取证 |
| 116b/117 | 30s 延迟 + 未上电读 PHY 复现早复位；发现 `tb371fc_phy_dump` 误读 `pll_base` | `31.7s` 释放后 `37.3s` 复位；定位 `phy_dump` 偏移错 `0x400` 及 `pm_runtime` 前访问寄存器隐患 |
| 118b | 修正 `phy_dump` 用 `phy->base` 与安全调用时机 + 180s 基线 | 抓到铁证：`phy_enable_done` 后 `pll_on=1`、`pll_ctrl=0x0, locked=0, clken=0` 且 `vco_prepare` 从未调用 |
| 119 | `clk.c` 新增 `clk_dev_has_clk_sync_state()` 修复 `genpd_sync_state` 永久泄漏 | **显示全通**：RCG 4→0，PLL0 锁定(`locked=1`)，IRQIN 0→16，DSI `-110` 12+→0，`vblank` 4+→0，`msmdrmfb` + SF + BootAnimation 每 16.6ms 翻页；暴露 `SystemServer` 缺 ashmem |
| 120 | 移植 `CONFIG_MEMFD_ASHMEM_SHIM=y` + 清理 `TB371FC_FB`/`SSPP` 每帧刷屏（`Image 173c842c...`，`recovery ac647ad3...`） | **ashmem 彻底修复**：`Failed to create ashmem=0`、`FATAL EXCEPTION=0`，`SystemServer` 推进至 `LightsService`/`DisplayManagerService (1840x2944@120Hz)`/`PackageManager`；`195.264s` 出现 `[dpu error]enc33 frame done timeout` 后立即硬锁死，约 30s 后 WDT 复位（~`224s`），与 `test-081/090/093/094/119` 同一现象 |
| 121b | NMI-safe `qcom_wdt` bark(`pretimeout=8`) + `ARM64_PSEUDO_NMI=y` + `HARDLOCKUP_DETECTOR_PERF=y` + `WATCHDOG_PRETIMEOUT_DEFAULT_GOV_PANIC=y` + `watchdog_thresh=3` + `RCU=5s` + 2s `TB371FC_HB` + `TB371FC_SNAP` + 3 `.ko` 重编（`Image 4aaa7a38...`，`recovery dcdf9888...`） | **排除 snapshot 路径 & 锁定时间轴**：`191.3s` `msm_disp_snapshot` 全程 `done`；`watchdog_pretimeout=8` 保住；`TB371FC_HB` 静态期稳态跳动(`commit 6->8`)，进入翻页(`197.441s commit=192 fdone=212 fdt=0`)后 `198.1–198.7s` 彻底硬锁死；直至 ~`226.7s` 硬件咬死前约 28s **零 NMI/hardlockup/softlockup/RCU/bark/心跳输出** |
| 122-staticfb | 静态 framebuffer 持续扫描对照（复用 `121b` 镜像，`115s` 补全 185s 前 NMI/PMU/bark 验证并 `ctl.stop` 停 `bootanim`/`surfaceflinger`/`vendor.hwcomposer-3`） | **决定性对照突破**：`arm-pmu` 8 核计数持续递增、`watchdog0` `timeout=30/pretimeout=8/gov=panic`、`watchdog_thresh=3`、`rcu_cpu_stall_timeout=5` 全部生效；`wdt_bark` 为 SPI `GICv3 32 Edge`（`request_nmi` 仅支持 `IRQF_PERCPU`）。纯内核 120Hz DSC 静态扫描（`commit=6 fdone=12 fdt=0 gmu=1`，背光 `128/2047`、`bl_power=0`）**稳定越过 198s 锁死窗口存活至 `348s+` 且全程不死**，证伪纯显示链路问题，根因锁定在 SF/drmhwc/Adreno650 高频翻页或 GPU 并发链路 |
| 123-60hz | 对照 B：原厂 `dfps_immediate_porch_mode_vfp` 60Hz 模式（仅改 `panel-novatek-nt36523.c` `vsync_start=3916, vsync_end=3918, vtotal=4100`，重编单模块 `panel-novatek-nt36523.ko`，保持 `Image 4aaa7a38...`/DSC/PM/cmdline 不变，`recovery 815f23cf...`） | **排除 120Hz 刷新率/带宽假设**：`pre185`（`115.79s`）`watchdog0`/`arm-pmu`/`watchdogd` 全项正常；`logcat` 确认 `DisplayDeviceInfo 1840x2944 renderFrameRate 60.0` 生效，`BootAnimation` 与 `drmhwc` 正常推帧；仍于 `197.496884s` 出现 `TB371FC_FDT cpu=1 enc=33 busy=0x1 cnt=0` -> `[dpu error]enc33 frame done timeout` -> `TB371FC_SNAP step=dsi idx=0` 后整机瞬时硬锁死，约 26s 后 WDT 复位（~`223.8s`）；证明根因在动态合成翻页路径（Adreno/GMU/SMMU vs DPU/drmhwc `enc33`）而非 120Hz 刷新率 |
| 124-nobootanim | 对照 C：复用 `123-60hz` 60Hz 镜像（`recovery 815f23cf...`，免刷机），`117.01s` 仅设 `debug.sf.nobootanimation=1` + `ctl.stop bootanim`（保留 `SurfaceFlinger`、`drmhwc`、`Adreno 650/FD650`、`SystemServer` 全链路运行） | **首次越过 198s 窗口并排除 `enc33` 首因**：`post185-t205`（`205.36s`）确认 `card0-DSI-1` `connected/enabled/dpms=On/60.0Hz`、`brightness=128`、`bl_power=0`、`dsi_isr=182/180`、`msm=20`；`SystemServer` 跑完 `startBootstrapServices`/`startCoreServices` 进入 `startOtherServices`（`SettingsProvider`）；约 `208.2s`（`last_snapshot=206.82s`，CDC 末行 `208.167736s`，WDT 复位 ~`237s`）仍静默硬锁死，但**全程零 `enc33 frame done timeout` 与零 `TB371FC_SNAP`**；另核实 `122-staticfb` 停 `SF` 后 `SystemServer` 一直卡等 `SurfaceFlingerAIDL` |
| 125-nozygote | 对照 D：复用 `123-60hz` 60Hz 镜像（免刷机），`115.48s` 仅停 `zygote` / `zygote_secondary`（阻止 `SystemServer` 启动），让 `SurfaceFlinger` + `drm_hwcomposer` + `BootAnimation` + `Adreno 650(FD650)` 全速 60 FPS 运行 | **决定性一刀切清（全程不死！）**：`adb_lost=0`，设备在 360s 抓包结束（`uptime=300.4s+`）时仍以 `TB371FC-LINUX618-DIAG` 在线；`BootAnimation` (`7145`) + `SurfaceFlinger` (`7003`) + `FD650` (`gmu=7`) 全速 **60.0 FPS**（`msm` IRQ `206s=895->1078`、`270s=4752->4936` 每 3s +184，`commit=2035 fdone=1044 fdt=0`）持续稳定运行无任何 `enc33`/总线死锁；**100% 排除显示/DPU/DSI/Adreno650/SF/BootAnim 根因，硬锁死 100% 由 `zygote`/`SystemServer` 启动后触发的某个系统服务/硬件路径引起** |
| 126-live | 对照 E：在 `125-nozygote` 实机在线至 **`438s–636s+`**（SoC 温度仅 `30–36°C`、空闲内存 `5.4GB`）后直接活体二分：<br>- E1 (`636.66s`)：8 路并发 APK 读 + `16MB fsync` 写（`232 MB/s`，`mmc0 IRQ 20562->22652`）与 60 FPS 动画并行<br>- E2 (`647.26s`)：停掉 13 个 vendor Power/Thermal/Light/Sensor/Perf HAL 后 `ctl.start zygote` | **进一步锁定在 `SystemServer` 后续唤醒的 0.2s 窗口**：<br>- **E1 全过**：`647.01s` 时显示已累计 `commit=54230 fdone=27292 fdt=0 gmu=7` 零超时，彻底排除 `sdhci-msm`/storage 并发 I/O 与温控/内存原因；<br>- **E2 验证**：因 `vendor.power` 被停，`system_server (26846)` 阻塞在 `PowerManagerService.nativeInit()` 等 `IPower/default` 满 67s，于 `735.9s` 触发 Android Watchdog 查杀并打印出 NMI backtrace（**这 75s+ 期间 `commit=65048 fdone=32736 fdt=0` 全程未硬锁死**）；随后 `init` 重启 `zygote` 与新 `system_server (29772)`，刚查询 `IPowerStats`/`IStats`/`IMemtrack`（`738.694s`）后仅 **0.20s**（`738.892s`）即触发 `enc33 frame done timeout` 并于 `TB371FC_SNAP step=kms` 整机硬锁死，已安全回到 `<DEVICE-SERIAL> fastboot` |
| 127-clean-zygote | 对照 F：复用 `123-60hz` 60Hz 镜像（免刷机），`115.50s` 先停 `zygote`（保留 `vendor.power` 等全部 HAL），让 SF + `BootAnimation` + `FD650` 在 `185–206s` 稳态运行后于 `206.46s` 干净启动 `zygote` | **排除 `zygote` 崩溃 `onrestart`**：`206.46s` 无异常地启动 `zygote (8311)`，无 HAL 重启干扰；`system_server (8827)` 启动约 14s 后于 `~220.6s`（`PackageManager` 扫描至 `DownloadProviderUi` 附近，无 `enc33`）再次触发同类静默硬锁死，`last_snapshot=219.16s`，WDT 复位后回到 `<DEVICE-SERIAL> fastboot` |
| 128-maxcpus4 | 对照 G：仅在 `123-60hz` 命令行追加单变量 `maxcpus=4`（内核/模块/initramfs 全不变，`recovery 7a94824f...`），验证大核集群 `cpu4–7` 是否为诱因 | **排除大核集群 `cpu4–7`**：`pre185`（`115.74s`）确认仅 `0-3` 四颗小核在线、`watchdog0`/`arm-pmu` 正常；仍于 `197.8–198.7s`（`system_server 8104` 刚推进到 `StartPowerManager` -> `StartLightsService` -> `StartDisplayManagerService` 之间，无 `enc33`）触发同类静默硬锁死，`last_snapshot=197.08s`，WDT 复位回 `<DEVICE-SERIAL> fastboot` |
| 129-maxcpus1 | 对照 H：仅在 `123-60hz` 命令行追加单变量 `maxcpus=1`（内核/模块/initramfs 全不变，`recovery a59d06b1...`），验证单核是否可消除跨核 SMP/IPI/CSD 锁死 | **彻底排除多核 SMP/IPI/CSD 跨核死锁**：全核 `TB371FC_HB` 仅在 `cpu=0` 运行（`252.197s commit=202 fdone=927 fdt=0 gmu=155`）；单核下启动较慢，`zygote (2719)` 于 `239.3s` fork `system_server (4057)`，甚至尚未推进至 `StartPowerManager`（logcat 仅到 `00:04:04.865 nativeloader`、`adsprpcd` 至 `00:04:12.689`），设备仍在 **`255.2–256.6s`**（零 `enc33`，kmsg 末行 `253.339s`，CDC 末行 `256.636s`）发生同类静默硬锁死，硬件 WDT 复位回 `<DEVICE-SERIAL> fastboot` |
| 130-live-hal-bisect | 对照 I：零重编复用 `123-60hz` 60Hz 八核镜像，`115s` 停 `zygote` 入稳态；`206.39s` 起以 12s 间隔逐项独立触发：`I2 IPower(INTERACTIVE/Interaction)`、`I3 ISystemSuspend(dumpsys/wake_lock)`、`I4 ILights+背光(128->256->128)`、`I5 Composer3/SF/IStats`；随后 `I6A` 仅停 `vendor.power` 并拉起 `zygote` 分段放行 | **I1～I5 独立触发全部稳态存活！**（`commit 920->3923`，`fdone` 至 `5677`，`fdt=0`，`gmu=7`）；彻底排除单一 Power/Lights/Suspend/Composer HAL 调用直接致死。随后 `I6A`（仅停 `vendor.power`，其余 HAL 运行）于 `259.13s` 拉起 `zygote (11804)` / `system_server (12364)`，在 `vendor.power` **仍为 `stopped`（尚未放行 `I6B`）** 时，于 `286.448s`（`system_server Watchdog WAITED_UNTIL_PRE_WATCHDOG -> dumpStackTraces/ProcessCpuTracker` 后数十毫秒，零 `enc33`）发生同类静默硬锁死并复位回 Fastboot |
| 131-stop11hals-boot | 对照 J：复用 `123-60hz` 60Hz 八核镜像，`115s` 停 `zygote` 并停掉全部 11 个高通/联想 Perf/Thermal/Sensor/PASR/Poweropt/eSE HAL（**保留 `vendor.power` 与 `vendor.light-qti` 正常启动不阻塞**），`207.71s` 拉起 `zygote` 全程跟踪 | **彻底排除全部 11 个非核心 vendor HAL**：`11` 个 HAL 全停且确认到 `207.09s`；`zygote (8682)` 启动后 `system_server (9261)` 顺利跑过 `Power`/`Lights`/`DisplayManager` 进入 `PackageManager` 并行解析阶段，仍在 **`222.5s`**（约 `14.8s` 后，`00:03:40.995`，零 `enc33`）静默硬锁死并复位回 Fastboot |
| 132-clean-cmdline-panic | 对照 K：零重编复用 `123-60hz` 内核/模块（`local-test-132-base`），移除 `nohz=off csdlock_debug=1 trace_event=... trace_buf_size=32K`，改为 `panic=1 audit=0 sysctl.kernel.hardlockup_panic=1 sysctl.kernel.softlockup_panic=1` | **`pre185`（`115.39s`）确认全部 sysctl 生效；`~199.9s` 仍静默冻屏（`188..199.9s` 零纯 `LOG_KERN` 错误）；主机单调时钟下 `usb_false -> r108_stage1` 为 `10.11s`（`snapshot_failing -> r108_stage1 = 34.95s`）**。后续 `test-133`（同 `panic=1`）回落到 `17.88s`/`32.03s` 且 `test-134`（`panic=15`）总计 `29.94s`，否定了 `panic=1` 因果归因，`usb_false -> stage1` 波动实为 Windows PnP 发现 USB 失联的滞后差异所致 |
| 133-warm-ramoops | 对照 L：在 `132` 基线追加 `reboot=w log_buf_len=4M` 进行两遍抓取（Pass 2 直接抓一阶段 kmsg） | **确认 `qcom_wdt 17c10000.watchdog` IRQ 132 已注册为 `mode=NMI pretimeout=8`、`armv8_pmuv3` 使用 NMI、`ramoops@9e400000` (1MB) 已注册；`~195.6s` 冻屏（`usb_false -> stage1 = 17.88s`，`fail -> stage1 = 32.03s`），一阶段报 `PMIC@SID0 Hard Reset and 'cold' boot` / `PS_HOLD` 且 `ramoops` 0 条记录**。注意 `test-133b/pstore-adb.txt` 有脚本引号错误，且空 `ramoops` + cold-boot PON 文案本身并不足以单凭此轮证实 DDR 被清空（与更可能原因 H1“硬件锁死前未曾进入 `panic()`”完全相容） |
| 134-kdiag | 对照 M：新增每核 250ms `HRTIMER_MODE_REL_PINNED_HARD` 心跳监测（1.2s fast stall 触发 NMI 全核回溯 + RPMh `irq_sts`/`tcs_in_use` + 线性 32bpp `msm_fb` 屏上黑底白绿字绘屏）与 `panic_notifier_list` 回调、`usb dwc3` IRQ 164 绑 CPU7、`panic=15`、`log_buf_len=4M`（`recovery b03a60e5...`） | **`pre185`（`115.84s`）确认 `TB371FC_KDIAG`（`cpuhp=205`）、`apps_rsc`（8 TCS）、`dwc3` IRQ 164 绑至 CPU7 全部生效；`TB371FC_FBFMT` 实证帧缓冲为线性 `2944x1840 stride=11776 XR24/AB24 mod=0x0 cpp=4`；`system_server (8941)` 运行至 `198.099s` 后静默冻屏（`fail->usbF = 18.78s`、`usbF->st1 = 11.16s`，总计 `29.94s`，与 `panic=1/10` 同样约 `30s` 硬件 `qcom_wdt` BITE 窗口，未因 `panic=15` 延长）。全程零 `TB371FC_FAST_STALL`、零 `TB371FC_HB`、零 NMI/WDT/panic 日志，且真机屏幕顶部亦无诊断横幅**（注：后续 `test-135` 实证 `CPU0/4` 其实活着，本轮无日志/无画面系 `CPU7` 绑死 USB IRQ 且 `FAST_STALL` 内 `trigger_all_cpu_backtrace` 与无栈帧留存导致） |
| 135-tracepipe-precrash | 对照 N：零重编复用 `134-kdiag` 镜像，`115.86s` 停 `zygote` 入稳态，`202.36s` 启用独立 tracefs 实例逐行流式落盘 `trace-pipe.txt`，观察 20s 无 Zygote 基线（517,639 行）后于 `223.7s` 拉起 `zygote` 并跟踪至复位 | **重大突破：真机屏幕顶部首次成功绘出完整 `TB371FC PANIC` 诊断横幅！**<br>- **RPMh 100% 清白**：`RPMH name=apps_rsc irq_sts=0x00000000 tcs_in_use=0x0 num_tcs=8`；<br>- **核状态彻底分明**：`CPU 1,2,3,5,6,7` 六核在 `238.457s`（`age=6106ms`，`C1 pid=10822 pidof->mod_memcg_state`、`C2 pid=443 ssrpcd->mas_wr_store_entry`、`C6 pid=89 kworker/u32:5->finish_task_switch`、`C7 pid=10656 system_server`、`C3/C5 idle`）同一 `250ms` 窗内冻结且**连 NMI 都停不住**（`SMP: failed to stop secondary CPUs 1-3,5-7`）；<br>- **`CPU0` 与 `CPU4` 仍存活**：`CPU0`（`age=4856ms`）在 `+1.25s` 触发 `FAST_STALL` 并被 `CPU4` 发出的 NMI 成功停核（`C0 on=0`）；`CPU4`（`age=1106ms`）在 `+5.0s` 触发 `panic()`（`244.563s`）并将报告绘到屏幕。<br>- **局限**：USB `dwc3` IRQ 此前绑死在冻结的 `CPU7` 上致 `ttyGS0` 断流；屏幕仅显示 12 行 `kmsg` 被摘要顶出真正的 panic 原文；`trace-pipe.txt`（80.9 万行）因包含 `cpu_idle`/`workqueue` 噪音在主机端滞后约 16s（停在 `222.368s`） |
| 136-fullscreen-kdiag | 对照 O：将 `kdiag` 升级为 `20ms` 精度 + 全屏 72 行预捕获 `kmsg`、`FAST_STALL` 不阻塞、`panic=30`、USB `dwc3` IRQ 留默认 CPU0、去除 `cpu_idle`/`workqueue` 的精简 `trace_pipe`（`recovery d15924d4...`） | **彻底排除高通硬件电源/时钟/SMC/总线子系统，并再次证实 `panic()` 实机运行**：<br>- `trace-pipe.txt`（601,766 行，**0 `LOST`**）实时追至 `239.376s`：全程 **0 `qcom_scm`、0 `regulator`、0 `interconnect`、0 `cpuhp`、0 `qcom_aoss/glink/smp2p`、0 `ras`、0 `vmscan`**，`rpmh`（`30/30`）与 `clk`（`prepare 24/24`、`enable 24/24`、`disable 21/21`、`unprepare 21/21`）全部 100% 成对闭合；<br>- `panic=30` 将 `fail->usbF` 从 `17.58s`（`panic=15`）准确拉长至 **`31.27s`**（`fail->st1 = 49.16s`），100% 证实每轮确已执行 `panic()`；<br>- `console-cdc.txt` 见 CPU5 在 `239.480s` 仍存活并报 `enc33 frame done timeout -> TB371FC_SNAP step=dsi idx=0`；屏幕上未出字系单槽位 `fb_active_vaddr` 指向了尚未 commit 上屏的后台缓冲 |
| 137-selfheal-ttygs0 | 对照 P：新增 `dwc3` IRQ 存活核 `irq_force_affinity()` 自救 + `u_serial` 改用 `system_unbound_wq` + 20ms 6 帧栈回溯 + `fb_slots[6]` 全缓冲绘屏，`panic=10`，`115.98s` 停 `zygote` 至 `207.47s` 干净拉起 `zygote`（`recovery 1200cc30...`） | **首次在无人工拍屏下由 `ttyGS0` 直接吐回完整 `TB371FC_RESCUE` 现场，并揭示各核“非同步、错峰 1.3s 级联失效”特征**：<br>- `223.900s`：`cpu0` 执行 `kdiag_rescue_work`，`irq_force_affinity(164, cpu0)` 返回 **`aff_rc=0`**，`console-cdc.txt` 与 `kernel-kmsg.txt` 完整收到全部 8 核快照与 `RPMH`（`irq_sts=0x00000000 tcs_in_use=0x0`）；<br>- **精确失响应时间阶梯**：大核 `C4`（`pid=8941 system_server`，`age=1219ms`，user mode `daif=0x0`，恰好与 logcat 末行 `00:03:42.629 PacProcessor` 毫秒级吻合）与 `C6`（`pid=1055 adbd`，`age=1219ms`，user mode `daif=0x0`）率先于 **`222.556s`** 失响应；随后 `C5`（`+40ms`）、`C3`（`+80ms`）、`C2`（`+180ms`）、`C7`（`+800ms`）、`C1`（`+1140ms`，logcat `adsprpcd` 跑至 `00:03:43.683`）在 `idle`（`arch_local_irq_enable -> WFI`）陆续失响应；`C0` 吐完 `TB371FC_RESCUE_DONE` 后亦未再输出（`fail->usbF=34.11s`，`usbF->st1=17.78s`，硬件 WDT 复位回 `<DEVICE-SERIAL> fastboot`） |
| 138-ftrace-rescue | 对照 Q：`u_serial.c` 扩 `GS_CONSOLE_BUF_SIZE=524288`，`kdiag` 降阈值至 `stall_ms=600`/`grace_ms=190000` 并于硬中断冻结时 `tracing_off()`、自救时调用 `ftrace_dump(DUMP_ALL)`；`207.72s` 武装 12 项内存 ftrace 事件（11 KB/CPU，无 `trace_pipe` 读端）后拉起 `zygote`（`recovery aaa807bc...`） | **提前至 600ms 抓到 `CPU1` 精确卡死在 `tlbi + dsb ish` 边界；`ftrace_dump()` 关中断打印期间触发核失响应未落盘**：<br>- `223.864s`（`now_ms=223802`）：`cpu2` 执行 `TB371FC_RESCUE`（`aff_rc=0`），`kernel-kmsg.txt` 完整收到了 `TB371FC_CPU0..7`、`TB371FC_RPMH`（`irq_sts=0x0, tcs_in_use=0x0`）及 `TB371FC_FTRACE_DUMP_BEGIN`；但 `ftrace_dump_one()` 全程持 `local_irq_save` 期间未等到 `TB371FC_FTRACE_DUMP_DONE` 即断连复位（`adb_lost=233.829s`，回到 `<DEVICE-SERIAL> fastboot`）；<br>- **`CPU1` 精确指令证据**（`vmlinux` `llvm-objdump`）：`CPU1`（`pid=10018 comm=printf`，`age=600ms`，`mprotect_fixup <- do_mprotect_pkey <- __arm64_sys_mprotect`）停在 `change_protection+0x1170/0x1358`（`0xffff800080381358`），紧邻 `arch/arm64/include/asm/tlbflush.h:223` 的 **`dsb ish`**（`tlbi vae1is`/`aside1is` 与可选二次 TLB 失效之后），同时 `CPU3`（`timeout`，`age=599ms`）、`CPU5`（`swapper/5`，`age=599ms`）、`CPU0`（`+40ms`）、`CPU7`（`+221ms`）、`CPU4/6`（`+581ms`）分批失响应 |
| 139-crumb-rescue | 对照 R：去除 `ftrace_dump()`，在 `tb371fc_kdiag` 新增每核 32 槽位无锁面包屑环并挂钩 6 处内核路径（`__gic_handle_irq`/`__gic_handle_nmi`、`invoke_syscall`、`do_mem_abort`、`process_one_work`、`csd_do_func`、`__schedule`），`stall_ms=400`，`u_serial.c` 改为 `queue_work_on(raw_smp_processor_id(), system_highpri_wq, &cons->work)`；`115.38s` 停 `zygote`，`207.19s` 拉起 `zygote`（`recovery 8136fe24...`） | **115s–221.6s 运行平稳，`221.6s` 起未等到 `TB371FC_RESCUE` 输出即整体失响应重启**：<br>- `pre185-verify.txt` 验证 `stall_ms=400 crumb=32` 初始化正常、6 处挂钩连续运行超 100 秒无异常；<br>- `zygote` 于 `207.19s` 启动后，`console-cdc.txt` 停在 `BEACON up=221.34`（`20:53:53.882`），`kernel-kmsg.txt` 停在 `221.648422`（`TB371FC_HB`），`android-logcat.txt` 停在 `00:03:41.473`（当时尚未观测到 `system_server` PID 上线），`20:54:20.710`（`+26.8s`）USB 断开并在 `20:54:38` 重入 Stage1 随后回 `<DEVICE-SERIAL> fastboot`；<br>- 期间 `console-cdc.txt` 与 `kernel-kmsg.txt` 均未出现 `TB371FC_RESCUE` 或 `TB371FC_CRUMB`，表明可能 8 核在 400ms 内同步/超快级联冻结，或 `kdiag_rescue_work_fn` / `u_serial` `queue_work_on(..., system_highpri_wq)` 在冻结现场本身未能完成排空 |
| 140-mem5g | 对照 S：cmdline 单变量追加 `mem=5120M` 将物理 RAM 截断在 `0x1edbf8fff` 以下（避开 `0x1f8c00000..0x280000000` 顶部 2.1 GiB；因 `pack-test.sh` 复用 `ACKOUT` 当前 `Image`，内核仍含 `139-crumb` 编译镜像），`116.04s` 停 `zygote`，`208.30s` 拉起 `zygote`（`recovery ff35cd69...`） | **已排除“高位物理内存越界”假说；即使砍掉 `0x1f8c00000` 以上全部高段内存仍在 +20s 冻结**：<br>- `pre185-verify.txt` 验证 `mem=5120M` 完全生效：`Early memory node ranges` 最高段截止于 `0x00000001edbf8fff`，`Memory: 4949632K/5242880K available`；<br>- 本次 `PackageManager` 扫完 292 个系统应用及非系统应用，随后在 `228.371s`（`console-cdc.txt` 23044 行）/`00:03:48.291` 整体失响应并硬件看门狗复位回 `<DEVICE-SERIAL> fastboot`（`test-140` 同样未在控制台吐出 `TB371FC_RESCUE`，需将 `u_serial.c` 恢复为 `test-137` 已验证的 `queue_work(system_unbound_wq)`） |
| 141-crumb-v2 | 对照 T：`u_serial.c` 恢复 `queue_work(system_unbound_wq, &cons->work)`，`tb371fc_kdiag.c` 恢复 `stall_ms=600` + `msleep(50)` 并将面包屑每核缩减为 6/2 条，`115.82s` 停 `zygote`，`207.49s` 拉起 `zygote`（`recovery 1ebc849d...`） | **`cpu3` 于 `222.848s` 成功自救并吐出首行 `TB371FC_RESCUE: reporter=cpu3 work_cpu=3 usb_irq=164 aff_rc=0 now_ms=222788`，但后续包未排空**：<br>- `kernel-kmsg.txt` 止于 `222.206s`，`console-cdc.txt` 于 `21:25:08.016`（`222.848s`）收到 `TB371FC_RESCUE` 首行后停止，`28.3s` 后（`21:25:36.329`）USB 断开并在 `21:25:54` 进 Stage1 回到 `<DEVICE-SERIAL> fastboot`；<br>- 证实仅靠 `system_unbound_wq` 仍可能在全核级联冻结期间把后续 `gs_console_work` 分派到已失响应的“伪空闲”核（或 `cpu3` 在第 2 包送出前自身冻结），需停止继续迭代 `kdiag`、直接推进去 `gicv3_pseudo_nmi` / `stop surfaceflinger` 等零编译对照实验 |
| 142-crumb-direct | 对照 U：`u_serial.c` 在 `gs_console_complete_out()` 中断上下文直接链式调用 `__gs_console_push_locked()` 并导出 `tb371fc_u_serial_kick()`；`tb371fc_kdiag.c` 维持 `stall_ms=600`/`msleep(50)` 并在收尾调用 `kick`；`116s` 停 `zygote`，`~207s` 拉起 `zygote`（`recovery 90c06b2f...`） | **无 `TB371FC_RESCUE` 输出，约 `221.7s` 静默冻屏回 Fastboot**：<br>- `pre185-verify.txt` 确认 `crumb=32v3 direct_usb=1`；`kernel-kmsg.txt` 止于 `221.708632s`（`221.636s TB371FC_HB commit=3512 fdone=1787 fdt=0 gmu=5`），`console-cdc.txt` 与 `kmsg` 均未见到 `TB371FC_RESCUE`；<br>- UTC `21:43:03.871`（2026-12-01）USB 断开，约 `3.9s` 后重枚举为 `<DEVICE-SERIAL> fastboot`；原因：`gs_console_write()` 首包仍走 `system_unbound_wq`，且 `600ms+50ms` 延迟使存活核在 `kick()` 前失响应 |
| 143-sf-zygote-bisect | 对照 V：**决定性零编译三段活体二分**（复用 `142` 镜像 `90c06b2f...`）：`115.6s` 停 `zygote`；Stage1 (`207.8s`) 停 `bootanim`/`surfaceflinger`/`vendor.hwcomposer-3` 后启动 `zygote+system_server`；Stage2 (`274.5s`) 单独拉起 `vendor.hwcomposer-3`；Stage3 (`309.4s`) `setprop debug.sf.nobootanimation 1; start surfaceflinger` | **确定性一刀切出互作条件（2×2 矩阵闭合！）：** <br>- **Stage1（66.7s，无 `SF/HWC`）+ Stage2（34.2s，仅有 `HWC`，无 `SF`）全程 100% 存活！**`TB371FC_HB` 稳态停在 `commit=1910 fdone=985 fdt=0 gmu=6`；`system_server (8984->14694)` 仅阻塞等待 `SurfaceFlingerAIDL`；<br>- **Stage3 启动 `surfaceflinger(15384)` 后仅 3.85 秒整机硬锁死！**：`309.37s` 拉起 `SF`（`SkiaGLRenderEngine` / `ro.hardware.egl=mesa` / `debug.sf.hw=0`、`vendor.hwcomposer-3(15387)`、`TB371FC_118 vco_prepare rc=0` 连屏，`HB` 推进至 `commit=1912 fdone=997 gmu=10`），`system_server(14694)` 放行并进入 `PackageManager` 扫描至 `313.215s` 后立即冻屏；`00:31:03.931` USB 失联，`00:31:21.962` 回 Stage1 随后回 `<DEVICE-SERIAL> fastboot` |
| 144-sf-tracepipe | 对照 W：复用 `142` 镜像（`90c06b2f...`），`115.5s` 停 `zygote`，`207.1s` 停 `sf`/`bootanim`/`hwc` 后起 `zygote(8689)+ss(9270)`；`246.4s` 挂接精简 `tb_sf` `trace_pipe` 并起 `vendor.hwcomposer-3`；`253.3s` 拉起 `surfaceflinger(12032)` | **双通道完整捕获现场：第二次实锤冻结精确卡在内核 TLB flush 边界！**<br>- `console-cdc.txt` 与 `kernel-kmsg.txt` 完整收到 **`TB371FC_RESCUE` (`cpu6`, `aff_rc=0`, `now_ms=261053`) 至 `TB371FC_CRUMB_DONE`**（`RPMH irq_sts=0x0, tcs_in_use=0x0`）；<br>- **精确冻结时序**：`CPU2`（`age=600ms`, 末面包屑 `260471.341ms FLT_IN pid=12331`）、`CPU5`（`age=580ms`, `260478.883ms FLT_IN pid=12040 RenderEngine`）、`CPU3`（`age=560ms`, `260497.825ms FLT_IN pid=1162 adsprpcd`）、**`CPU4`（`age=560ms`, `pid=1161 adsprpcd`, `pc=tlb_flush_mmu_tlbonly+0x418/0x49c <- unmap_page_range+0x1058/0x109c`）** 于 `260.47–260.51s` 先后冻结，而 **`CPU0/1/6/7`** 继续存活输出 `CRUMB_DONE`（`261.113s`）甚至 ADB `stage-poll` 响应至 **`262.97s`** 后再复位回 `<DEVICE-SERIAL> fastboot`；<br>- `sf-tracepipe.txt`（131.5 MB，`246.653s..253.804s`，55 `LOST`）因高通大量事件在 `SF` 启动后 0.5s 断流，证实 `253.8s` 前 `iommu`/`csd`/`ipi` 正常成对 |
| 145-memsweep-tlb | 对照 X：**零编译纯内存压力验证**（复用 `142` 镜像 `90c06b2f...`）：`118.5s` 停 `zygote`（全程保持关闭）；`205.8s` 在 `tmpfs` 下用 `dd if=/dev/zero` 逐块 128 MiB 清扫新分配物理页（原计划 1A→1B→1C） | **颠覆性突破：无需 `zygote`/`system_server`，纯物理内存写入清扫第 8 块（刚过 896 MiB）即精准复现完全同款整机硬锁死！**<br>- `phase1a-memsweep.txt` 记录初始 `MemFree=4454780 kB, MemAvailable=5211392 kB`，`CHUNK 1..7`（累计 896 MiB，`~731–805 MB/s`）均通过，第 7 块完结于 `207.63s`（`avail=4546972 kB`）；<br>- **第 8 块期间（`~207.7s`）直接触发同款级联硬锁死**：`console-cdc.txt` 完整吐出 **`TB371FC_RESCUE` (`cpu0`, `aff_rc=0`, `now_ms=208292`) 至 `TB371FC_CRUMB_DONE`**（`208.353s`）：`CPU7`（`pid=8502 comm=dd`, `age=619ms`, 末面包屑 `SYS_IN __arm64_sys_writev`）率先失响应，随后 `CPU2/5/6`（`age=579ms`, 均停在 `FLT_IN`）、`CPU4`（`age=499ms`, `FLT_IN`）陆续冻结，`CPU0/1/3` 存活至 `208.806s` 后 WDT 复位回 `<DEVICE-SERIAL> fastboot`；彻底证明**先前的 `zygote+SF` 互斥只是跨过总内存水位门槛的间接效应，真因在于内核分配/写入特定物理页范围（或相关内存/总线/MMU 状态）** |
| 146-pfn-probe | 对照 Y：静态编译 ARM64 `pfn_probe`（复用 `142` 镜像 `90c06b2f...`），`115s` 停 `zygote`，在 **`PRE185`（`t=123..125.7s`，`msm_drm`/DPU/GPU/SF 尚未加载前）** 以每块 4 MiB 递进写入匿名页并实时经 `/proc/self/pagemap` 将 PA 区间刷入 `/dev/kmsg` | **彻底排除 `msm_drm`/GPU/SF 驱动！并将致死物理地址精准锁定在跨过 `0x1d3418000` 的 `c=286`：** <br>- `PRE185`（显示与 GPU 全程未加载）连续通过 `c=0..285` 共 `286` 块（`1144 MiB`，`total_dma=0, total_norm=292864, total_hi2g=0`，`min_pa=0x1068c8000`, `max_pa=0x1d3418000`）；<br>- 末条安全日志于 `125.709690s` 完成 **`c=285 mb=1144 pa=0x1d3019000..0x1d3418000 avail=4498168 kB`**，紧接着写入 **`c=286`（越过 `0x1d3418000`）瞬间硬锁死**（早于 `190s` `kdiag` 宽限窗，WDT 复位回 `<DEVICE-SERIAL> fastboot`）；<br>- 与 `test-140`（`mem=5120M` 上限 `0x1edbf8fff` 仍含 `0x1d3419000` 故死）及 `test-145`（`avail=4546972 kB -> CHUNK 8` 跨过同段即死）严丝合缝闭环 |
| 147-mem4g | 对照 Z：基于 `142` 载荷仅在 `cmdline` 追加 `mem=4096M` 并打包重刷（`recovery 6cd3a145...`），放开 `zygote`/`SF` 完整自然开机 | **二阶段正常进入至切根，`95.16s` 二阶段 `/system/bin/init` 链接失败触发 panic 并回滚回 `<DEVICE-SERIAL> fastboot`：** <br>- `Memory: 3925764K/4194304K available`；SD 三镜像校验通过并成功挂载 `/system` (`loop0`)、`/vendor` (`loop1`) 切根，但 `95.163s` 报 `linker: CANNOT LINK EXECUTABLE "/system/bin/init": library "libc.so" not found: needed by main executable` 随后 panic 重启（未达 `adbd`） |
| 148-mem4608 | 对照 AA：基于 `142` 载荷仅在 `cmdline` 追加 `mem=4608M`（截断在 `0x1cdbf8fff`，低于 `0x1d3418000` 坏区 `88 MiB`，`recovery 86556738...`），全程不停止 `zygote`/`SF` 自然开机；随后在活体机上定位并放行权限阻塞（`unblock_backlight_148.sh` 与 `unblock_pdb_148.sh`） | **历史性突破：`mem=4608M` 彻底消除整机硬件硬锁死，并首次打通至 `sys.boot_completed=1`！**<br>- 首段自跑 `484s+` 全程零冻结（`commit=26,250, fdone=13,449, fdt=0, gmu=6`），阻断在 `PhotonicModulator -> ILights.setLightState (EACCES)`；<br>- 活体查明 `vendor/bin/tb371fc-autoconfig.sh` 在 Android `init`（`umask 077`）下创建的 bind 视图 `/sys/class/backlight`（第 190 行）与 `/dev/block/bootdevice{,/by-name}`（第 267 行）均为 `0700 root:root`，依次放行 `chmod 0755` 后分别解除 `ILights`（`5-0011/brightness` `102->128->102` 正常）与 `PersistentDataBlockService init timeout`（`/dev/block/loop54` 读写 `frp`）；<br>- **实机稳定运行至 `uptime=1085.01s`（~18 分钟，`TB371FC_HB commit=80,748 fdone=41,027 fdt=0 gmu=6`）首次达成 `sys.boot_completed=1`（`ba=1 bc=1`）**；随后在 `bc=1` 后约 10–17s（早于 `/init` 第 50 行 `sleep 1200` 计时器）复位回 `<DEVICE-SERIAL> fastboot`，需在 `test-149` 全程挂接 `ttyGS0` 捕获 `boot_completed=1` 触发链路 |
| 149-boot-completed | 对照 AB：`tb371fc-ktz8866.c` 注册名改为 `"panel0-backlight"`、`vermagic` 与内核一致、`/init` 兜底 `sleep 1200 -> 2700`（`recovery 999e5d15...`），全程挂接 CDC+ADB 捕获跨 `boot_completed=1` 复位链路 | **`/sys/class/backlight` 恢复真实 `sysfs 0755` 与原生 `panel0-backlight`，且首次跑通 `bootanim=stopped`：** <br>- 因 `init.qcom.rc` 未赋予 `bl_power` 与 `0664` 写权，活体补授 `0664 root:system` 后于 `451.76s` 到达 `sys.boot_completed=1` 并于 `453.46s` 停止 `bootanim`；<br>- 随后在 `458.08–458.20s` 出现两条 4 字节 DSI 命令与 `TB371FC_SNAP step=atomic` 并立即回 Fastboot（非 30s 看门狗硬锁死） |
| 150..153 | Codex 对照组（跳过 `msm_disp_capture_atomic_state` / 跳过显示快照排队 / 拉长 `screen_off_timeout=600000` 并首次截得 `WelcomeActivity` 欢迎页 `98,953 B` / `TB371FC_DCS` 追踪 DSI opcode，分支 `origin/exp/ack-postboot-bringup` `678b3ff` + `test-153`） | **彻底锁定 `boot_completed=1` 后 8 秒复位真凶：`tb371fc-android-guard`（`guard.c:148-155`）！**<br>- `test-150/151` 跳过快照后仍复现同秒级复位，`test-152` 证实 `PowerManagerService=Awake`；<br>- **`test-153-ack-dsi-command-trace` 在 `console-cdc.txt` 实锤捕获 `[445.070824] TB371FC_DCS host=1 type=0x5 opcode=0x28/0x10 tx_len=1 pid=156 comm=tb371fc-reboot`**：系无头测试时期的 `guard.c` `relay()` 主动监听 `TB371FC_NATIVE_SYS_BOOT_COMPLETED` 并触发 `8s` 后调用 `/bin/tb371fc-reboot` 关屏重启回 Fastboot（同时含 `1150s` 上限） |
| 154-no-autoreboot | 对照 AC：基于逐字节匹配的 `local-test-075-zygote-fd/guard.c` 移除 `TB371FC_NATIVE_SYS_BOOT_COMPLETED` 触发并将 `deadline` 调为 `2700s`（`recovery 9f93cf10...`），早放行 `bootdevice`/`panel0-backlight`，跨过 `boot_completed=1` 后禁用 SetupWizard 进入真实 Launcher 桌面 | **历史性里程碑：首次彻底跨过开机后 8 秒自动重启，并稳定运行至真实 LineageOS 23 `QuickstepLauncher` 桌面（871s+ 持续在线）！**<br>- `456.32s` 达成 `sys.boot_completed=1`，零冻结、零重启、`TB371FC_HB commit=31472 fdone=16137 fdt=0 gmu=34` 零 underrun；<br>- 抓取并经 Python 校验 `welcome_154.png`（`1840x2944`, `98,953 B`, `184` 色）与 `launcher_154.png`（`1840x2944`, `1,156,958 B`, `2449` 色，`QuickstepLauncher`）；<br>- **用户实测与活体诊断确认两项待收敛项**：① **触控无效**（当前 DTB 未合入 `spi14/NVT-ts-spi`，`/dev/input*` 为空）；② **屏幕偏暗**（默认 `screen_brightness=102` 直接写入 `max_brightness=2047` 仅 ~5% 亮度，且设 `persist.sys.phh.backlight.scale=1` 反将 `140/220` 缩为 `13/29`，实测直写 `1100` 恢复正常，需在 `tb371fc-ktz8866.c` 改为 `max=255` 并线性映射 `0..2047`） |
| 155-touch-brightness | 对照 AD：合入天马 `spi14`（`800000.dma`/`8c0000.geniqup`/`880000.spi`/`touchscreen@0` + `/lib/firmware/novatek_ts_tm_fw_6.bin`）并编译 `nt36523_ts.ko`（全 52 项 modversions 校验通过），同时将 `tb371fc-ktz8866.c` 改回 `max_brightness=255`（线性映射至 `0..2047`，`recovery e073079a...` `81,281,024 B`） | **亮度滑块彻底修复；锁定触控“先加载后被 TDDI 面板复位抹除” + 切根后 `-ENOENT` 双根因：**<br>- `234.25s` 达成 `sys.boot_completed=1` 并稳定运行至 `601.63s+` `QuickstepLauncher`（`launcher_155.png`: `1840x2944`, `1,150,100 B`）；用户实测 **亮度正常**（`max=255`，`settings put system screen_brightness 100->200->160` 同步生效）；<br>- **触控失败根因定位**：`nt36523_ts` 于 `76.87s` 在 initramfs 成功读取 `PID=6068`/`fw_ver=0x1A` 并注册 `/dev/input/event0`（`NVTCapacitiveTouchScreen`），但未挂接 `drm_panel_follower`，在 `~185s` `panel-novatek-nt36523` 执行 `tb371fc_reset()` 后 TDDI 易失 RAM 触控固件被清空（`NVT-ts-spi` 中断恒为 `0`），同时 `getevent -pl` 因叠加乘以 `super_resolution=10` 报出 `184000x294400`；<br>- 此外切根后在线 `unbind/bind spi14.0` 证实：虽 `/vendor/firmware/novatek_ts_tm_fw_6.bin` 可见，但 ACK `kernel_read_file_from_path_initns()` 沿用已清空的 `init_task` 根返回 `-2`（需改为 `CONFIG_EXTRA_FIRMWARE` 内置固件 + `drm_panel_follower`） |
| 156-touch-panel-follower | 对照 AE：`nt36523_ts` 以 `drm_panel_follower` 注册，并在 `panel_prepared` 后重载 `novatek_ts_tm_fw_6.bin`，自然开机（`recovery 056c5486...`，采集 `520s`） | **触控驱动首次在面板复位后存活、并被 Android 识别为可用设备，但本轮未观测到真实触摸事件**：<br>- `185.78s` probe（`is_follower=1`）→ `185.99s` 固件更新成功 `<187478 us>`、`fw_ver=0x1A PID=6068`、`registered DRM panel follower successfully`；`188.42s` panel unprepare → `188.87s` 再次 prepare 并完成第二次固件下载 `<187784 us>`；<br>- 但 `189.56s` `nvt_check_fw_reset_state: error, retry=51`（第二条重载后的复位检查未通过）；`/proc/interrupts` 的 `NVT-ts-spi` 计数恒为 `1`，`SurfaceFlinger` dump 中 `Last Raw Touch` 为空、`TouchStatesByDisplay: <no displays touched>`；<br>- `android-logcat` 已见 `EventHub: New device: id=1 NVTCapacitiveTouchScreen`，`InputReader` 先按 viewport 未就绪置 `DISABLED`，`07:55:53.273` 重配为 `size 1840x2944 mode DIRECT display 0`；`363s` 执行 SPI unbind/bind，返回 `rc=0`；<br>- 整机正常：后段采样 `456.54s` 已为 `sys.boot_completed=1`，`458.35s` 已为 `bootanim=stopped`，桌面稳定、采集按 `520s` 正常收尾（非崩溃复位）；<br>- **用户在在线重绑之后确认触控可用（2026-12-02 17:06）**。157 对照再次捕获自动恢复返回 -1 且 IRQ 计数为 0。自动恢复及坐标缩放待验收。见 [157 记录](docs/PORTING/TEST-157-ACK-SCREEN-CYCLE.md) |
