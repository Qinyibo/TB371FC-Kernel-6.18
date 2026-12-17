# TB371FC / ACK 6.18.65 显示链路 —— 交接文档（给 Antigravity）

> **状态更新（2026-12-01 21:45，至 `test-128-maxcpus4`）**：本文原记录的 `115/116`「DSI `-110` / `CMD_DMA_DONE` 不完成」卡点已于 **`test-119`** 通过修复 `drivers/clk/clk.c`（`clk_dev_has_clk_sync_state()`）彻底解决；`SystemServer` `ashmem` 崩溃已于 **`test-120`** 通过移植 `CONFIG_MEMFD_ASHMEM_SHIM=y` 解决。当前最新进度、已排除项（显示/Adreno650/60Hz/120Hz/BootAnim/存储 I/O/大核 `cpu4-7` 等）及仅剩的 **`SystemServer` 启动后全核静默硬锁死** 复核材料，请直接阅读 [ACK-KNOWLEDGE.md](ACK-KNOWLEDGE.md) 与 [docs/PORTING/44-2026-12-01-TEST-119-TO-128-FREEZE-ISOLATION.md](docs/PORTING/44-2026-12-01-TEST-119-TO-128-FREEZE-ISOLATION.md)。

最后更新：2026-12-01 21:45（已归档 `test-119`–`test-128` 证据、配置、补丁与脚本）
交接方：DS Bot「Chief」（原主 Bot，上下文已用尽）
接手方：Google Antigravity

---

## 0. 一句话目标

把联想小新 Pad Pro 12.7（TB371FC / spinel / SM8250）跑起来的 ACK 6.18.65 内核，
从「DRM 已注册但面板初始化失败」推进到「物理屏幕点亮 + Android 完整桌面」。

---

## 1. 现状（一句话）

DRM/GPU/分配器/合成器全部就绪，SMMU 故障已清零，**唯一卡点**是 DSI 命令的
`CMD_DMA_DONE` 完成事件从不置位，导致面板初始化命令全部 200 ms 超时（`-110`）。
最新一轮（115/116）证据指向：**命令发到了 DSI1（从链路/SLAVE），而从链路自身 PLL 是关断的，主链路 PHY0/DSI0 还没取证**。

---

## 2. 设备与启动架构（必须先理解，否则看不懂日志）

**两阶段启动，不是普通刷机：**

1. **阶段一**：OEM recovery_a（原厂 4.19 内核 `4.19.325-perf+-recovery-kexec`）→ 出诊断信息 → 主机发触发串 `TB371FC-LINUX618` → `kexec` 载入我们的 6.18 内核 + payload。
2. **阶段二**：6.18 启动我们的 initramfs → 挂 TF 卡（只读）→ 把 system/vendor/data 展开到 RAM → `switch_root` 进 Android。
3. **关键限制**：6.18 的内核 console 走 `console=ttyGS0`（USB CDC），而 CDC gadget 由 initramfs 的 `/init` 建立，**所以 6.18 的前 ~2.9 秒日志在采集里看不到**。取证要么把动作延后，要么在 initramfs 里回放 dmesg。
4. 当前 payload 带 `tb371fc_dsi_delay_ms=180000`：DSI probe 延迟到 180 秒后释放，等 ADB/CDC 起来再初始化显示，这样崩溃时可取证。**ACK 在 115 里把它改成 0s 采过一轮日志，这是可逆的参数，不是正式修复。**

---

## 3. 当前基线（必须继承，不许回退）

| 项 | 值 |
|---|---|
| 工作树 | `/var/tmp/ack-61865-build`（`src/kernel_common-c22205f6…`、`out/`） |
| 内核版本串 | `6.18.65-tb371fc-android16-firststage` |
| 基线 Image（113） | `99556672bc4ca044e50368c6da0b7c47c57cc5674da9dd2e66f880b5fc3923f5` |
| 基线 recovery（113） | `2d5515e1eefc954cd7c1702c1de9c39967b8c15a765282dfdc91b4124e308ba5` |
| 仓库 | `github.com/Qinyibo/TB371FC-Kernel-Evolution`，分支 `review/offline-round1`，最新 `26261f3` |

### 五项已固化修复（都在 ACK 树里，别动）

1. **106 内置 A650 GPU 固件**：`CONFIG_EXTRA_FIRMWARE` 打包
   `a650_sqe.fw`（sha `c863ceac…`，**不要换成 vendor 的 b4c27420**）、`a650_gmu.bin`（`df79fa84…`）、
   `qcom/sm8250/lenovo/tb371fc/a650_zap.{mdt,b00,b01,b02}`；`CONFIG_EXTRA_FIRMWARE_DIR=/var/tmp/ack-61865-build/fw-embedded`。
   DTB 的 `zap-shader firmware-name` **保持设备专属路径，不要改**。
   （背景：内核 `firmware_class.path` 为空只找 `/lib/firmware`，initramfs 里固件在 `qcom/` 子目录、switch_root 后又消失，所以编进内核。）
2. **109 显示 DMA 接管**：`dpu_kms_hw_init()` 内、`_dpu_kms_mmu_init()` **之前**调用
   `dpu_kms_halt_legacy_scanout()`：按 catalog 停 INTF timing → 有界等 `CTL pending_flush` 清零 →
   `ctl->ops.reset()` → 复查 → 有残留返回 `-EBUSY`。效果：**SMMU translation fault 从 20+ 降到 0**。
   （背景：bootloader 遗留扫描输出还在读 `framebuffer@9c000000` 物理地址，域一切换就 translation fault。）
3. **110 DSI 返回值传播**：`msm_dsi_host_xfer_prepare()` 检查 `pm_runtime_get_sync` /
   `link_clk_set_rate` / `link_clk_enable`，失败走 `err_pm_put` 回滚。**实测这三条从未失败** → 排除电源/时钟准备失败。
4. **113 托管内存释放**：`dpu_hw_intf_init()` / `dpu_hw_ctl_init()` 用 **`drmm_kzalloc`** 分配，
   释放必须用 **`drmm_kfree(dev, …)`**。曾错用 `kfree()` → SLUB freelist 损坏 → 延迟 Oops（地址 0x101，
   栈 `drmm_kmalloc ← dpu_hw_ctl_init ← dpu_rm_init`）。**这条是硬规则：托管/普通分配不能混。**
5. **参数**：`tb371fc_dsi_delay_ms=180000`、`dsi_get_config()` 的 runtime PM 返回值修复、cmdline 已去掉 `ftrace_dump_on_oops`（它会用 ftrace 缓冲淹没 Oops 调用栈）。

### 已撤销的实验
- 114：临时清 `DSI_TRIG_CTRL.BLOCK_DMA_WITHIN_FRAME`（bit12）。**证伪**：实测该位确实置位（`saved=0x80001004`），
  清掉后回读生效（`0x80000004`），命令**仍然 -110**。改动已回滚。

---

## 4. 当前卡点：完整证据链

### 4.1 现象
```
DMATX pre  len=8 ctrl=0x1f7 st0=0x0 intr=0x2010002 clk=0x23f
DMATX post ret=-110 ctrl=0x1f7 st0=0x0 intr=0x2010002
DSIXFER tx type=0x39 len=2 ... ret=-110
panel-novatek-nt36523 ae94000.dsi.0: failed to initialize panel: -110
TB371FC_IRQIN = 0        （handler 一次未进）
```
每条命令都精确等满 **200 ms** 才超时。

### 4.2 寄存器解码（已核对 ACK 的 `dsi.xml`）
`INTR_CTRL = 0x2010002`：
- bit1 = `MASK_CMD_DMA_DONE`（已使能）
- bit16 = `VIDEO_DONE`
- bit25 = `MASK_ERROR`
- **bit0 = `CMD_DMA_DONE` = 0** ← **完成事件根本没发生**，不是中断没送达

`ctrl=0x1f7`（ENABLE+CMD_MODE_EN 已置）、`clk=0x23f`（byte/escape/DSI/PCLK 全开）、`st0=0x0`（无错误位）。

### 4.3 已排除的假设
| 假设 | 结论 |
|---|---|
| 电源/时钟准备失败 | 排除（110 三条失败路径从未触发） |
| `BLOCK_DMA_WITHIN_FRAME` 帧内阻塞 | 排除（114 清位无效） |
| 中断分发故障 | 排除（bit0 本身为 0，是完成事件缺失） |

### 4.4 最新进展（115/116，ACK 跑的）
```
命令只走 DSI1；STATUS0 恒 0（DMA 未启动）；TRIG_DMA 悬置 1；
PHY1 = SLAVE、自身 PLL 关断；主链路 PHY0/DSI0 未取证
```

### 4.5 关键代码路径（`drivers/gpu/drm/msm/dsi/dsi_host.c`）
- `dsi_cmds2buf_tx()` → `dsi_cmd_dma_add()` 组包 → `dsi_cmd_dma_tx()`
- `dsi_cmd_dma_tx()`：`dma_base_get()` → `reinit_completion(&dma_comp)` → `dsi_wait4video_eng_busy()`
  → `msm_dsi_manager_cmd_xfer_trigger(id, dma_base, len)` → `wait_for_completion_timeout(200ms)`
- `TRIG_CTRL` 编程在 879-886 行：`TE | MDP_TRIGGER(TRIGGER_NONE) | DMA_TRIGGER(TRIGGER_SW) | STREAM(channel)`
- DMA 地址/长度：`REG_DSI_DMA_BASE` / `REG_DSI_DMA_LEN`（2426-2427 行）
- IRQ：`dsi_host_irq()`（1702 行），读 `REG_DSI_INTR_CTRL` 后**立即写回清除**，再按 `DSI_IRQ_CMD_DMA_DONE` 调 `complete(&dma_comp)`

### 4.6 下一步建议（按优先级）
1. **确认触发侧**：`msm_dsi_manager_cmd_xfer_trigger()` 在 bonded 模式下应该触发哪几路？
   现在只走 DSI1 是否就是错？bonded DSI 里 **PLL0 驱动双链路，从链路 PLL1 本来就不该独立锁定**——不要把它当故障。
2. **补齐主链路**：PHY0/DSI0 的 `CLK_STATUS(0x11c)`、`LANE_STATUS`、`LANE_CTRL`、`CMD_DMA_CTRL` 取证
3. **PLL0 实际锁定**：看 `CLK_STATUS` 的 `PLL_UNLOCKED` 位（**API 返回成功 ≠ PLL 已锁**）
4. **DMA 是否进入执行**：触发后短窗读 `STATUS0`（BUSY），以及 FIFO / PHY(`DLN0_PHY_ERR`) / ACK / hw timeout 寄存器
5. 若发现触发侧/主从配置错误，直接修 `dsi_manager.c` 或 phy 主从配置

**注意（重要判据）**：`DMA_LEN` 从 0x84→0x8 这类变化**只能证明软件写入生效，不能证明 DMA 执行成功**。

### 4.7 115/116 原始证据（ACK 实机采集，`D:\capture\test-116\`）

```
TB371FC_D115 pre  id=1 lane_ctrl=0x10000000 cdma_ctrl=0x14000000 fifo=0x11111310
                  trig_ctrl=0x80001004 trig_dma=0x1 dma_base=0x2000 dma_len=0x4
TB371FC_PHY1: usecase=2 status_one=0x22 pll_locked=0 cmn_ctrl0=0x4e
              clk_cfg0=0x0 clk_cfg1=0x0 lock_ovr=0x80
TB371FC_D115 post id=1 ctrl=0x1f7 st0=0x0 clk_ctrl=0x23f clk_st=0x6343 intr=0x2010002
TB371FC_D115 post id=1 timeout=0x0 ack_err=0x0 dln0_err=0x88888 err_mask=0x13ff3be0
                  phy_reset=0x0 reset=0x0
dsi_cmds2buf_tx: cmd dma tx failed, type=0x39, data0=0xff, len=8, ret=-110
mipi-dsi ae96000.dsi.0: failed to send panel command 0xff: -110
panel-novatek-nt36523 ae94000.dsi.0: failed to initialize panel: -110
```

判读：
- **`id=1`：命令只经 DSI1（ae96000，从链路）发出**，主链路 DSI0 没有参与
- **`PHY1 pll_locked=0`**：从链路 PHY 的 PLL 从未锁定（bonded 模式下它本不该自己锁，但**主链路 PHY0/PLL0 是否已启动，本轮没取证**）
- **`trig_dma=0x1` 前后不变**：DMA 触发一直悬置，硬件没消费
- **`timeout=0x0 ack_err=0x0`**：没有硬件超时、没有 ACK 错误 → 进一步支持"命令根本没开始跑"，而不是跑失败
- `dln0_err=0x88888`、`fifo=0x11111310` 需要对照 SM8250 DSI 手册解读（尚待确认）
- `clk_st=0x6343`（CLK_STATUS）需按 bit 定义确认 PLL_UNLOCKED 位

### 4.8 当前主假设（基于 4.7，优先验证）

**面板初始化命令发得太早：在 DSI 链路/PLL 尚未使能时就发了命令。**

依据链：
1. 命令发出的时机是 `nt36523_probe()` 里（`devm_mipi_dsi_attach` → 之后立刻初始化面板），
   此时 `msm_dsi_manager_enable` 还没跑过，**PHY PLL（bonded 模式下的 PLL0）可能尚未启动**。
2. `PHY1 usecase=2` 说明驱动认为链路"已用"，但 `pll_locked=0`。
3. `triggerdma` 悬置、无 timeout/ack 错误、`CMD_DMA_DONE` 不置位——
   典型的"时钟没到、命令队列不启动"，而不是"发了失败"。
4. 之前所有失败都发生在 `panel init`，而**视频输出阶段还没走到过**，所以从未验证过 PLL 起来后命令链路是否正常。

**验证方式（一次上机）**：
- 在 DSI0/DSI1 的 `msm_dsi_phy_enable`/PLL init 前后加标记，确认面板 init 命令发出时 PLL0 是否已锁定
- 如果确认"命令早于 PLL"，修复方向是把面板初始化序列从 `probe` 移到 `.prepare`/`.enable`
  （面板驱动 `panel-novatek-nt36523.c` 里 `nt36523_probe` 与 `nt36523_prepare/enable` 的职责划分）
- **不要**为了让它过而延长超时或提前盲目开 PLL——要先证明时序错了

---

## 5. 环境与命令（照抄可用）

### 5.1 编译
```bash
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export ARCH=arm64 LLVM=1 LLVM_IAS=1
cd /var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
make O=/var/tmp/ack-61865-build/out -j16 Image     # 增量约 2 分钟
```

### 5.2 打包（TF 启动用 recovery）
```bash
wsl -e bash /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-evidence-dpu/pack-test.sh <tag> <源 payload 目录>
# 例：pack-test.sh 117-pll /var/tmp/tb371fc-los23-local-20261128/local-test-113-drmmfix
```
脚本会自动：替换 Image → 重算 SHA256SUMS → 校验 payload → 打 recovery → 读回比对 → 输出 recovery 哈希。

### 5.3 上机（刷 recovery_a + 引导 + 四路采集）
```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File D:\capture\run-test-082.ps1 `
  -Tag test-117 -Recovery D:\capture\test-117-img\tb371fc-android16-firststage.img `
  -Reboot -Seconds 600 -PostLossSeconds 120 -AdbPort 5038
```
采集落 `D:\capture\test-<NNN>\`：`console-cdc.txt`（主）、`android-logcat.txt`、`kernel-kmsg.txt`、`events.jsonl`（USB 时间线）。

### 5.4 设备与工具
- 设备 `<DEVICE-SERIAL>` / spinel / slot a / unlocked
- adb：`E:\android-sdk\platform-tools\adb.exe`，**端口 5038**，需 `ADB_LIBUSB=1`
- fastboot：`E:\android-sdk\platform-tools\fastboot.exe`
- 时间线：DSI 在 uptime **约 185 秒**释放（180 s 延迟），所以刷机后要等 ~200 秒才有显示相关日志

### 5.5 git
```powershell
git -C <HOST-HOME>\Documents\Codex\2026-11-28\new-chat-4\work\offline\wt-review add -A
git -C ... commit -m "..."
git -C ... push origin review/offline-round1
```
**注意：WSL 里直连 GitHub 不通、也无代理**，必须用 Windows 侧 git（走 FlClash `127.0.0.1:7890`）。

---

## 6. 关键文件索引

| 路径 | 内容 |
|---|---|
| `work/offline/wt-review/ACK-KNOWLEDGE.md` | **知识库**：环境常量、启动架构、五项修复详情、卡点解码、代码路径、教训、轮次记录。**先读这个** |
| `work/offline/wt-review/evidence/los23/test-105-114-ack-display/README.md` | 105–114 完整技术报告（含每轮哈希） |
| `work/offline/wt-review/evidence/los23/test-097-104-display-bisect/README.md` | 097–104 隔离实验记录（SMMU 定位过程） |
| `work/offline/wt-evidence-dpu/pack-test.sh` | 打包脚本 |
| `D:\capture\run-test-082.ps1` | 上机脚本 |
| `D:\capture\test-<NNN>\` | 每轮真机采集 |
| `/var/tmp/ack-61865-build/{src,out}` | ACK 源码与产物 |
| `/var/tmp/tb371fc-los23-local-20261128/local-test-113-drmmfix/payload` | 基线 payload（Image/DTB/initramfs/cmdline） |

---

## 7. 红线（用户明确要求，违反即返工）

**禁止**：
- 延长超时时间
- 屏蔽/吞掉 Oops 或 translation fault
- 伪造 completion 事件
- 关闭 IOMMU 或强制 bypass
- 改 SID / DTB 里的设备专属路径
- 跳过面板初始化
- 写入实体 UFS / 实体 FRP 分区
- 回退到旧内核

**必须保留**：关键分区保护、实体 UFS 只读、Fastboot 回退能力。

**用户不接受**：
- 假修复（用放宽/屏蔽冒充修复）
- 只有观测没有变量变化的实验轮次
- 把"寄存器回读变化"当作"硬件执行成功"

---

## 8. 踩过的坑（省时间用）

1. **看 Oops 必须关 `ftrace_dump_on_oops`**，否则 ftrace 环形缓冲会把 `Call trace` 冲到几万行之后被控制台截断。
2. **早期日志不可见**是架构限制（CDC 从 2.9 s 才有），不是采集脚本坏了。
3. **延迟发作的堆破坏看起来像"偶发崩溃"**——113 那个 Oops 每次崩在 `dpu_rm_init`，真凶却在更早的 `kfree`。
4. **`drmm_*` 与 `kzalloc` 的释放接口不能混用。**
5. **模块构建三个坑**：`scripts/config` 要用绝对路径；新 Kconfig 符号在 `.config` 里没有对应行，`olddefconfig` 会默认成 n；`make M=` 不跑 syncconfig，要先用目录目标再 `M=` 链接。
6. **SMMU 故障会掩盖下游故障**：DSI 的 -110 曾是 SMMU 故障的连带后果，修掉 SMMU 后才看到真正卡点。

---

## 9. 交接边界

- 真机操作（刷机、引导、采集）由执行方直接完成，不需要用户代为操作；**唯一需要用户配合的是物理拔插 TF 卡**。
- 每轮结束只回报三行：改了什么 / 真机数字 / 下一步。
- 每轮结束把新结论追加进 `ACK-KNOWLEDGE.md`（第 7 节加一行，新事实补进对应章节），保持文档是"唯一事实源"。
