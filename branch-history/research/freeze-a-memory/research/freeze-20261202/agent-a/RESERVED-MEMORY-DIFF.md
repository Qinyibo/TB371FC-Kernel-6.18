# 保留内存 / splash 窗口对照

冻结 SHA：`4cd07760643fa2b2f81080e48fafc86558267db7`。离线对照，**不是**越界根因结论。

## 1. 源码在哪里

- 冻结仓库的 ACK 上游树（WSL）`.../arch/arm64/boot/dts/qcom/` **没有** `*tb371fc*` DTS 文件。`out/arch/arm64/boot/` 仅有 `Image`，没有编译好的 tb371fc dtb 文件名。
- 设备树来自仓库 `patches/display`、`patches/diagnostic`、`patches/platform` 以及打包流程，而不是 vanilla ACK。
- 本机只读找到较旧的探测文件（2026-11-28，**可能与当前刷机 DTB 有漂移**）：
  - `/var/tmp/tb371fc-tianma-20261128-codex/dtb-probe/sm8250-lenovo-tb371fc-kexec-memory.dtsi`
  - 副本：`_scratch/sm8250-lenovo-tb371fc-kexec-memory.dtsi`

## 2. TB371FC 探测窗口 vs 同 SoC 参考板

| 来源 | 节点 | 地址 | 大小 | 备注 |
|---|---|---|---|---|
| TB371FC kexec-memory.dtsi（2026-11-28 探测） | `chosen { framebuffer@9c000000 }` compatible `simple-framebuffer` | `0x9c000000` | `0x78c000`（约 7.9 MiB） | 宽 2944、高 672、stride 11776、格式 a8r8g8b8。该 dtsi **没有**写出 `reserved-memory { no-map; }`  splah 节点 |
| 知识库 109 历史故障 | bootloader framebuffer 窗口 | `0x9c000000–0x9c78c000` | `0x78c000` | SMMU translation fault，`iova_to_phys=0`，域建立后 0.8 ms。109 在 `_dpu_kms_mmu_init` 前 halt 遗留 scanout 后，fault 20+ → 0 |
| sm8250-sony-xperia-edo.dtsi | `framebuffer@9c000000` 与 `cont_splash_mem: memory@9c000000` | `0x9c000000` | `0x2300000`（35 MiB） | 参考板同时有 reserved-memory |
| sm8250-xiaomi-pipa.dts / elish-common.dtsi | 同上量级 | `0x9c000000` | `0x2300000` | `cont-splash@9c000000` |
| sm8250-samsung-common.dtsi | 同上 | `0x9c000000` | `0x2300000` | reserved-memory `memory@9c000000` |
| sm8250.dtsi | `reserved-memory` 在 `:771`；`apps_smmu: iommu@15000000` 在 `:5875` | 多组 iommus | — | 公共 SMMU SID，禁止在诊断中改 SID |

## 3. 解读与限制

- 历史 SMMU 故障的物理窗口与当前探测的 simple-framebuffer **一致**（`0x78c000`）。109/113 已处理“切域前未停遗留 DMA”和 `drmm` 释放混用。这是已修复路径，不是 test-125 之后那类 SS 窗口锁死的证据。
- 与多家 sm8250 设备相比，TB371FC 探测大小更小（7.9 MiB vs 35 MiB）。若运行时 DTB **没有**把 splash 标成 `no-map` 保留，内核仍可能把该窗口当可用内存，与 bootloader/GPU 扫描冲突——这是**候选 DT 风险**（E1），需要用**当前刷机 DTB** 反编译 `reserved-memory` 才能升级证据，不能用 11-28 探测文件代替。
- `kexec-memory.dtsi` 里 `&{/memory@80000000}` 是运行时 FDT/iomem 生成的可用内存切片，包含大量不连续区间（含 `0x90500000` 大小 `0xbb00000` 等）。未做完整与 vendor 4.19 DT 的逐项差分（会越出本回合只读拷贝范围）。若主执行端要做差分，应只读导出当前 `/sys/firmware/devicetree` 或解包当前 recovery 中的 DTB。

## 4. 不做什么

不要为了“对齐参考板”就把 splash 扩到 `0x2300000` 或关闭 IOMMU。任何 DT 改动都必须单独对照、可证伪，并避开冻结分支。
