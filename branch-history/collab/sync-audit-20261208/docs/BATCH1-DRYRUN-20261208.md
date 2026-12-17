# 第 1 批 cherry-pick 只读预演（2026-12-08）

- 依据：Gemini 5 项决策；基线 `sync/bringup-20261207` = `e9d7367`；目标源 `6261c8f`（50 提交）
- 性质：**只读预演**，未执行任何 cherry-pick / merge / 落盘；未触碰任何远端协作分支；未刷机
- 方法：`git merge-tree <C^> e9d7367 <C>` 三方合并预测 + 文件创建者溯源 + 热点文件逐提交块归属

## 1. 结论摘要

1. **Venus 链路存在批外前置缺失**：`6261c8f` 的热点文件块依赖 `1663e75`（37 行重合）与 `6b56e08`（13 行重合），二者**未列入任何批次**。
2. **`214f6cd`（第 1 批）依赖被禁动的 `ffbb6da`**：其音频策略块是在 ffbb6da 引入的代码上改写的，无法独立移植。
3. **文件存在性无缺失**：第 1 批触碰但基线不存在的文件，**全部由第 1 批内部提交创建**，无批外前置。
4. 热点文件冲突集中在 **6 个第 1 批提交**；其余冲突为批内顺序依赖，按序应用即自动消解。

## 2. 第 1 批应用顺序（20 个，按分支原始顺序）

| # | SHA | 主题 | 热点文件 | 对基线冲突 |
|---|---|---|---|---|
| 2 | 41f5e98 | Hall 皮套 + 41 传感器冷启动恢复 | 是 | 热点文件 |
| 3 | e166d07 | USB OTG 双角色 + exFAT + vold | 是 | 热点文件 |
| 27 | 214f6cd | BT A2DP/HearingAid → sysbta | 是 | 热点文件 |
| 29 | a612251 | PD3.0/PPS + SMB1396 + CTN730 WLC | 是 | 热点文件 |
| 30 | 6861905 | Type-C DP Alt-Mode（PS5169） | 是 | 热点文件 |
| 32 | 259f560 | SMB1396 关泵与 PPS 回退验证 | 否 | 批内顺序 |
| 37 | be01f48 | Codec2 拆除时保留排队缓冲 | 否 | 无 |
| 38 | 36b9dd2 | LineageOS 23 Codec2 构建 + HD 探针 | 否 | 无 |
| 39 | c65037f | 恢复 LOS23 Soong 产品配置 | 否 | 批内顺序 |
| 40 | a7fa326 | 记录 Venus Soong 依赖图 | 否 | 批内顺序 |
| 41 | 639c628 | 镜像源批量 Venus Soong 依赖 | 否 | 批内顺序 |
| 42 | 71406f4 | 替换主机恢复 Venus Soong 工具链 | 否 | 批内顺序 |
| 43 | 3e12f78 | Android 16 Soong 编译 Venus 对象 | 否 | 批内顺序 |
| 44 | f3e2d60 | 记录 Venus Codec2 IOVA fault | 否 | 批内顺序 |
| 45 | 01c2000 | 追踪 Venus Codec2 输入 DMA-BUF | 否 | 无 |
| 46 | af46050 | 修正 Venus AVC 归属（文档） | 否 | 批内顺序 |
| 47 | c5ad69d | Venus DMA-BUF IOVA 追踪补丁 | 否 | 批内顺序 |
| 48 | 0ae14aa | 修正 Venus trace 构建状态（文档） | 否 | 批内顺序 |
| 49 | 4e76146 | Venus trace 模块 ABI 失败（文档） | 否 | 无 |
| 50 | 6261c8f | Venus DMA-heap 解码持久化 | 是 | 热点文件 + 3 文件 |

## 3. 前置完整性核查

**文件存在性：全部通过。** 第 1 批触碰而基线缺失的文件，创建者均在第 1 批内：
`36b9dd2` 创建 `docs/PORTING/77-*`、`evidence/2026-12-07-venus-soong/*`；`c65037f` 创建 `sync-venus-soong-mirror.py`；`a7fa326` 创建 `stage-venus-soong-archive.sh`；`639c628` 创建 `diagnose-venus-soong.sh`；`71406f4` 创建 `evidence/2026-12-08-venus-soong/restore.txt`；`01c2000` 创建 `docs/PORTING/79-*` 与 `codec2-v4l2-input-dmabuf-identity.patch`；`c5ad69d` 创建 `docs/PORTING/80-*`；`a612251` 创建 `tb371fc_smb1396_pps.c`（`259f560` 后续修改）；`e166d07` 创建 `HANDOFF-2026-12-06-ACK618-UFS.md`。

**内容依赖：存在批外缺失。** 热点文件逐提交新增行重合检测：

| 第 1 批提交 | 依赖的批外提交 | 重合行 | 批外提交归属 |
|---|---|---|---|
| 6261c8f | `1663e75` | 37 | 未分配（LOS23 C2_V4L2） |
| 6261c8f | `6b56e08` | 13 | 未分配（闪光灯/清理 QTI 编码器） |
| 6261c8f | `a596f87` | 10 | 第 3 批 |
| 6261c8f | `edcbb6d` | 6 | 第 3 批 |
| 6261c8f | `ea56983` / `ffbb6da` | 3 / 3 | 相机 / 图形禁动 |
| 41f5e98 | `a596f87` | 11 | 第 3 批 |
| 41f5e98 | `edcbb6d` | 7 | 第 3 批 |
| 41f5e98 | `30541ca` | 4 | 第 2 批 |
| 214f6cd | `ffbb6da` | 4 | 图形禁动（含音频块） |
| 6861905 | `ea56983` | 3 | 相机 |

## 4. 热点文件以外的冲突文件

**真实跨批冲突（需人工决策）**
- `HANDOFF-2026-12-06-VENUS-HEVC.md` — `6261c8f` vs `30541ca`（第 2 批）
- `HANDOFF-2026-12-06-ACK618-UFS.md` — `6261c8f` vs `1f055fe` / `845da25`（第 2 批）/ `3164acb`（第 3 批）

**批内顺序依赖（按序应用自动消解）**
- `tools/bringup-20261207/fastcharge-smb1396/tb371fc_smb1396_pps.c`（`a612251` → `259f560`）
- `scripts/los23/host/VenusMediaCodecProbe.java`（`36b9dd2` → `6261c8f`）
- `docs/PORTING/77-*`（`36b9dd2` 起 7 次修改）、`79-*`（3 次）、`80-*`（2 次）
- `scripts/los23/native/diagnose-venus-soong.sh`（4 次）、`sync-venus-soong-mirror.py`、`stage-venus-soong-archive.sh`
- `evidence/2026-12-08-venus-soong/restore.txt`、`dmabuf-identity-small-avc.txt`

## 5. 热点文件 `pack-ack618-ufs-cloud.sh` 功能块归属

规模：`e9d7367` 964 行 → `6261c8f` 2019 行（+1229 / −174）；24 个提交触及。

**第 1 批（可移植）**
- `e166d07` — USB OTG 双角色（DWC3 `usb@a600000` ↔ PM8150B `typec@1500`）
- `41f5e98` — SLPI SEE 冷启动 sensors-hal 重启 + 霍尔桥接（等 72s / 重试 2 轮）
- `214f6cd` — BT A2DP/HearingAid → `sysbta_audio_policy_configuration.xml` + `a2dp_offload`/`splita2dp` build.prop
- `a612251` — SMB1396 / PS5169 / CTN730 I2C 总线启用 + network 定位兜底 + 模块持久化
- `6861905` — DP Alt-Mode：`vreg_l18a` → `usb_1_qmpphy@88e8000` → `mdss_dp@ae90000` → `PS5169@28` → `port@1`
- `6261c8f` — `stage_venus_vendor()`（Venus 固件 SSR 投放 + `debug.c2.use_dmabufheaps=1`）+ `media_codecs_c2.xml` QTI/OMX 清理

**第 2 批（音频，本轮不动）**
- `30541ca` 四扬 TFA9894 持久化；`1f055fe` LPI DMIC + rxmacro/txmacro + SoundWire + WCD938x MIC BIAS；`845da25` fuse.ko

**第 3 批（指纹，本轮不动）**
- `a596f87` Goodix 节点 + ufshc 软链 + `modem_a` 挂载 + fps_hal 兜底
- `edcbb6d` Gatekeeper credential 保护 + FRP 别名 + `qsee_pid_now()` / `wait_qsee_ready()`
- `3c332db` QSEECOM ion heap 限制 + `/dev/video14` 权限（含 Venus 相关部分）

**图形栈禁动（必须排除）**
- `ffbb6da` — 移除 `lib64/hw/vulkan.adreno.so`、`lib/hw/vulkan.adreno.so`、4 个 vulkan permission XML，以及 `build.prop` 中 `ro.hardware.vulkan=` 删除
- ⚠️ 同一提交还含音频策略块（USB Device/Headset → `usb_audio_policy_configuration.xml`），是 `214f6cd` 的前置，**需拆分移植**

**未分配（需归类）**
- `6b56e08` QTI/OMX 编解码器声明移除块；`1663e75` `ENABLE_C2_V4L2` 持久化 + `c2-v4l2` VINTF + `init.tb371fc.video.rc`
- `ea56983` / `ca4cab3` / `bb20623` / `e80ef1d` 相机块；`3164acb` Wi-Fi phy0 / ADSP-SLPI 等待块
- `2963934` / `be14b59` / `d971860` / `37964c8` LOS23 多媒体块

## 6. 需 Gemini 决策项

1. `6261c8f` 的热点文件块依赖 `1663e75` 与 `6b56e08`（均未分配）：是把这 2 个提交补进第 1 批，还是按决策 4 做一次性手工摘取？
2. `214f6cd` 依赖 `ffbb6da` 的音频块：确认只移植音频策略部分、排除全部 vulkan 改动。
3. `6261c8f` 在两份 HANDOFF 文档上与第 2/3 批冲突：以 `e9d7367` 侧为骨架只取 Venus 段落，还是整份取 `6261c8f` 版本？
4. `3c332db` 的 `/dev/video14` 权限属第 3 批，但 Venus 设备侧解码可能需要：是否提前单独摘取该 hunk？
5. `41f5e98` 与 `a596f87`（11 行）、`edcbb6d`（7 行）重合：Hall/传感器块是否与指纹块存在真实耦合，还是仅为脚本框架共用？
