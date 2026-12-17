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
| 设备 | HA1W0JA3 / spinel / slot a / unlocked |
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
  - 发生时所有在线 CPU **瞬时全部停摆**，约 `28–30s` 内无任何 `NMI`/`arm-pmu` hardlockup/`softlockup`/`RCU`/`wdt_bark`/`TB371FC_HB` 输出（但此前 `126 E2` Watchdog 查杀已证明 `NMI backtrace` 本身可工作），直至 APSS WDT 硬件咬死拉低 `PS_HOLD`（4.19 `qpnp-power-on` 已核实）重启回 `HA1W0JA3` Fastboot。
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
| 126-live | 对照 E：在 `125-nozygote` 实机在线至 **`438s–636s+`**（SoC 温度仅 `30–36°C`、空闲内存 `5.4GB`）后直接活体二分：<br>- E1 (`636.66s`)：8 路并发 APK 读 + `16MB fsync` 写（`232 MB/s`，`mmc0 IRQ 20562->22652`）与 60 FPS 动画并行<br>- E2 (`647.26s`)：停掉 13 个 vendor Power/Thermal/Light/Sensor/Perf HAL 后 `ctl.start zygote` | **进一步锁定在 `SystemServer` 后续唤醒的 0.2s 窗口**：<br>- **E1 全过**：`647.01s` 时显示已累计 `commit=54230 fdone=27292 fdt=0 gmu=7` 零超时，彻底排除 `sdhci-msm`/storage 并发 I/O 与温控/内存原因；<br>- **E2 验证**：因 `vendor.power` 被停，`system_server (26846)` 阻塞在 `PowerManagerService.nativeInit()` 等 `IPower/default` 满 67s，于 `735.9s` 触发 Android Watchdog 查杀并打印出 NMI backtrace（**这 75s+ 期间 `commit=65048 fdone=32736 fdt=0` 全程未硬锁死**）；随后 `init` 重启 `zygote` 与新 `system_server (29772)`，刚查询 `IPowerStats`/`IStats`/`IMemtrack`（`738.694s`）后仅 **0.20s**（`738.892s`）即触发 `enc33 frame done timeout` 并于 `TB371FC_SNAP step=kms` 整机硬锁死，已安全回到 `HA1W0JA3 fastboot` |
| 127-clean-zygote | 对照 F：复用 `123-60hz` 60Hz 镜像（免刷机），`115.50s` 先停 `zygote`（保留 `vendor.power` 等全部 HAL），让 SF + `BootAnimation` + `FD650` 在 `185–206s` 稳态运行后于 `206.46s` 干净启动 `zygote` | **排除 `zygote` 崩溃 `onrestart`**：`206.46s` 无异常地启动 `zygote (8311)`，无 HAL 重启干扰；`system_server (8827)` 启动约 14s 后于 `~220.6s`（`PackageManager` 扫描至 `DownloadProviderUi` 附近，无 `enc33`）再次触发同类静默硬锁死，`last_snapshot=219.16s`，WDT 复位后回到 `HA1W0JA3 fastboot` |
| 128-maxcpus4 | 对照 G：仅在 `123-60hz` 命令行追加单变量 `maxcpus=4`（内核/模块/initramfs 全不变，`recovery 7a94824f...`），验证大核集群 `cpu4–7` 是否为诱因 | **排除大核集群 `cpu4–7`**：`pre185`（`115.74s`）确认仅 `0-3` 四颗小核在线、`watchdog0`/`arm-pmu` 正常；仍于 `197.8–198.7s`（`system_server 8104` 刚推进到 `StartPowerManager` -> `StartLightsService` -> `StartDisplayManagerService` 之间，无 `enc33`）触发同类静默硬锁死，`last_snapshot=197.08s`，WDT 复位回 `HA1W0JA3 fastboot` |
| 129-maxcpus1 | 对照 H：仅在 `123-60hz` 命令行追加单变量 `maxcpus=1`（内核/模块/initramfs 全不变，`recovery a59d06b1...`），验证单核是否可消除跨核 SMP/IPI/CSD 锁死 | **彻底排除多核 SMP/IPI/CSD 跨核死锁**：全核 `TB371FC_HB` 仅在 `cpu=0` 运行（`252.197s commit=202 fdone=927 fdt=0 gmu=155`）；单核下启动较慢，`zygote (2719)` 于 `239.3s` fork `system_server (4057)`，甚至尚未推进至 `StartPowerManager`（logcat 仅到 `00:04:04.865 nativeloader`、`adsprpcd` 至 `00:04:12.689`），设备仍在 **`255.2–256.6s`**（零 `enc33`，kmsg 末行 `253.339s`，CDC 末行 `256.636s`）发生同类静默硬锁死，硬件 WDT 复位回 `HA1W0JA3 fastboot` |
| 130-live-hal-bisect | 对照 I：零重编复用 `123-60hz` 60Hz 八核镜像，`115s` 停 `zygote` 入稳态；`206.39s` 起以 12s 间隔逐项独立触发：`I2 IPower(INTERACTIVE/Interaction)`、`I3 ISystemSuspend(dumpsys/wake_lock)`、`I4 ILights+背光(128->256->128)`、`I5 Composer3/SF/IStats`；随后 `I6A` 仅停 `vendor.power` 并拉起 `zygote` 分段放行 | **I1～I5 独立触发全部稳态存活！**（`commit 920->3923`，`fdone` 至 `5677`，`fdt=0`，`gmu=7`）；彻底排除单一 Power/Lights/Suspend/Composer HAL 调用直接致死。随后 `I6A`（仅停 `vendor.power`，其余 HAL 运行）于 `259.13s` 拉起 `zygote (11804)` / `system_server (12364)`，在 `vendor.power` **仍为 `stopped`（尚未放行 `I6B`）** 时，于 `286.448s`（`system_server Watchdog WAITED_UNTIL_PRE_WATCHDOG -> dumpStackTraces/ProcessCpuTracker` 后数十毫秒，零 `enc33`）发生同类静默硬锁死并复位回 Fastboot |
| 131-stop11hals-boot | 对照 J：复用 `123-60hz` 60Hz 八核镜像，`115s` 停 `zygote` 并停掉全部 11 个高通/联想 Perf/Thermal/Sensor/PASR/Poweropt/eSE HAL（**保留 `vendor.power` 与 `vendor.light-qti` 正常启动不阻塞**），`207.71s` 拉起 `zygote` 全程跟踪 | **彻底排除全部 11 个非核心 vendor HAL**：`11` 个 HAL 全停且确认到 `207.09s`；`zygote (8682)` 启动后 `system_server (9261)` 顺利跑过 `Power`/`Lights`/`DisplayManager` 进入 `PackageManager` 并行解析阶段，仍在 **`222.5s`**（约 `14.8s` 后，`00:03:40.995`，零 `enc33`）静默硬锁死并复位回 Fastboot |
