# TB371FC 同步审计交接（2026-12-08）

- 审计方：本地 Codex 会话（**全程只读审计**）；交接对象：远程架构 Agent（Gemini）
- 范围：Android 16 + Linux 6.18 统一整合，**不含 AOSP 17 QPR2**；本轮**未刷机**
- 未执行：push 到现有协作分支、merge、cherry-pick、reset、清理未跟踪文件

## 0. 仓库与谱系

- 仓库：`Documents/Codex/2026-11-20/new-chat-6/work/TB371FC-Kernel-Evolution`（origin `Qinyibo/TB371FC-Kernel-Evolution`）
- 本机 20 个 worktree **共享同一对象库**（3 packs / 9496 objects / 32.44 MiB）
- 远端旧整合分支 `collab/tb371fc-sync-20261206` 头 = `7bc67bc`（已核实）

```
collab/tb371fc-sync-20261206   7bc67bc
  ⊂ collab/tb371fc-bringup-20261207   e9d7367   ← 本次同步基线
    ⊂ collab/aosp17-qpr2-offline-prep c084dc7   ← bringup + 2 个 AOSP17 文档提交，本轮排除
collab/ack618-usb-bugfix       0ae14aa   ← 独立线：相对 bringup 独有 48、落后 162
```

我方现状：审计前在 `exp/linux618-source-rebuild` @ `9cb863f`，工作区干净。我方**唯一**独有提交 `9cb863f`（R108 恢复脚本，5 文件）已推送为 `origin/exp/chief-scripts-20261201`；另一提交 `d32c25b` 已以 `bce5f4b` 等价存在于所有协作分支。

## 1. 历史候选 `536c0f1`：**本机不存在**

- `git cat-file -t 536c0f1` → `fatal: Not a valid object name`；`git rev-list --all | grep ^536c0f` → 0 命中；`git reflog --all` 无记录
- 20 个 worktree 共享同一对象库，故同样不存在；`2026-11-28/new-chat-4/work/*`、`ACK16`、`tb371fc-romqa`、`.dsh` 工作区均非 git 仓库
- **内容层面未丢失**：后摄校色 `d235ee6`（已在 bringup）、Venus `be01f48`/`01c2000`/`c5ad69d`、四扬回退 `30541ca`（后两者在 ack618 线）
- **待确认**：若仍需保留 `536c0f1`，须由持有方重新提供 SHA 或补丁，本机无法复原

## 2. 本机封存镜像（只读，未刷机）

全部位于 `D:\capture\`，均带 `SHA256SUMS`；仓库内无任何被跟踪或未跟踪的镜像。

| 目录 | 内容 | 大小 | 时间 |
|---|---|---|---|
| `TB371FC-20261207-CURRENT-ROLLBACK/` | boot_a / dtbo_a / vendor_a.raw | 100663296 / 25165824 / 899739648 | 12-07 19:27 |
| `TB371FC-20261207-TWRP-STAGED/` | boot_a / dtbo_a / vendor_a.raw | 同上 | 12-07 19:51 |
| `TB371FC-20261207-INTEGRATION-PREFLIGHT/` | boot_a / dtbo_a / Module.symvers / kernel.config / vendor-ufs.raw | 79130624 / 4299963 / 1403491 | 12-07 19:31 |
| `TB371FC-20261207-BOOT-V9-DP-NOT-FLASHED/` | boot_a（**未刷入**） | 100663296 | 12-07 20:41 |
| `TB371FC_20261206_094330_IMPORT_REPRO/` | boot_a / dtbo_a / Module.symvers | 100663296 / 25165824 / 976776 | 12-06 09:54 |

`CURRENT-ROLLBACK` 校验值：boot_a `3278af4d…d1e22`、dtbo_a `c1000d95…dd372`、vendor_a.raw `b08b1c21…cd016`；`INTEGRATION-PREFLIGHT` 另有 Module.symvers `335b6a14…59b1f`、kernel.config `2331360d…a8221`。`BOOT-V7-OMX-NOT-FLASHED`、`BOOT-V9-DP-NOT-FLASHED` 目录名即表示未刷入，仅可作回退参考。

## 3. `ack618-usb-bugfix` 相对 `e9d7367` 的 48 个提交

判定依据（只读）：提交实际触碰的文件在 `e9d7367` 与其父提交之间是否已分歧；`分歧` = 需三方合并的潜在冲突文件数。**48 个提交全部不触碰我方 `9cb863f` 的 5 个文件。**

| SHA | 模块 | 主题 | 文件/分歧 | 判定 |
|---|---|---|---|---|
| 30541ca | AUD | 四扬 TFA9894 + 冷启动 Audio HAL | 20/16 | 高 |
| 845da25 | AUD | fuse.ko + Audio HAL 采集校验 | 5/5 | 高 |
| dd67e78 | AUD | qs_pcm.c 换行 bug + 静音日志 | 3/3 | 高 |
| 1f055fe | AUD | WCD938x AMIC1 采集 + snd-usb-audio | 7/3 | 中 |
| 214f6cd | AUD | BT A2DP 改走 sysbta HAL | 1/1 | 低 |
| 3164acb | CAM | DPU 144Hz max_bw + 9ms 冷启动传感器 | 38/35 | 高 |
| 6b56e08 | CAM | PM8150L 闪光灯 + 清理 QTI 编码器 | 3/2 | 中 |
| bb20623 | CAM | camera-provider LD_PRELOAD 修黑屏 | 2/2 | 中 |
| e80ef1d | CAM | 持久化 rgb_preview=1 防 SF 崩溃 | 2/2 | 中 |
| ea56983 | CAM | S5K4H7 后摄 + 冷启动 Aperture | 2/1 | 低 |
| ca4cab3 | CAM | GT9772 AF + HI1339 双摄 | 77/1 | 低 |
| c88b885 | DOC | HI1339 人脸解锁验证 | 1/1 | 低 |
| a596f87 | FP | Goodix 归档 + QSEE 识别诊断 | 16/9 | 高 |
| 3c332db | FP | QSEECOM ion heap 限制 + video14 权限 | 3/3 | 高 |
| 4ba948e | FP | QSEE 日志注册 + Goodix 时序 | 5/2 | 中 |
| d46deed | FP | 冷启动首次 Goodix 枚举 | 3/1 | 低 |
| 4971905 | FP | UFS RPMB 恢复记录 | 3/1 | 低 |
| d53c201 | FP | 录入重叠与解锁失败记录 | 2/1 | 低 |
| eee074b | FP | 实时 Goodix 枚举与模板访问 | 3/1 | 低 |
| edcbb6d | FP | QSEOS_VERSION_14 + 冷启动解锁 | 24/2 | 低 |
| 2963934 | LOS23 | 移除 qdgralloc/omx32 | 2/2 | 中 |
| be14b59 | LOS23 | 剥离 vendor VINTF 的 media.omx | 2/2 | 中 |
| d971860 | LOS23 | CrOS Gralloc0 shim | 3/2 | 中 |
| 1663e75 | LOS23 | ENABLE_C2_V4L2=0 | 2/2 | 中 |
| 37964c8 | LOS23 | 移除 qti c2@1.0，pin ccodec=4 | 2/2 | 中 |
| ffbb6da | LOS23 | 移除 vulkan.adreno.so + USB-C 音频 | 1/1 | 低 |
| a612251 | PWR | PD3.0/PPS + SMB1396 + CTN730 WLC | 7/1 | 低 |
| 259f560 | PWR | SMB1396 关断与 PPS 回退验证 | 10/1 | 低 |
| 6861905 | DP | PS5169 redriver + QMP PHY + MDSS DP | 3/1 | 低 |
| 41f5e98 | SNS | hall 皮套 + 41 传感器冷启动恢复 | 5/1 | 低 |
| e166d07 | USB | USB OTG 双角色 + exFAT + vold | 5/1 | 低 |
| 3e12f78 | VEN | Android 16 Soong 编译 Venus 对象 | 3/3 | 高 |
| 639c628 | VEN | 镜像源批量 Venus Soong 依赖 | 4/2 | 中 |
| 71406f4 | VEN | 替换主机恢复 Venus Soong 工具链 | 5/3 | 中 |
| f3e2d60 | VEN | 记录 Venus Codec2 IOVA fault | 6/2 | 中 |
| c65037f | VEN | 恢复 LineageOS 23 Soong 产品配置 | 3/1 | 低 |
| a7fa326 | VEN | 记录 Venus Soong 依赖图 | 3/1 | 低 |
| c5ad69d | VEN | Venus DMA-BUF IOVA 追踪补丁 | 3/1 | 低 |
| be01f48 | VEN | Codec2 拆除时保留排队缓冲 | 6/0 | 直接 |
| 36b9dd2 | VEN | LineageOS 23 Codec2 构建 + HD 探针 | 5/0 | 直接 |
| 01c2000 | VEN | 追踪 Venus Codec2 输入 DMA-BUF | 4/0 | 直接 |
| af46050 | DOC | 修正 Venus AVC 归属 | 2/2 | 中 |
| 027b71d | DOC | BT A2DP DEVICE_VERIFIED + 外设总结 | 1/1 | 低 |
| 1518a50 | DOC | 冷启动首触与唤醒证据 | 3/1 | 低 |
| 2d8afac | DOC | 短超时挂起对比 | 2/1 | 低 |
| 75af1d0 | DOC | 标记系统挂起未测、空闲唤醒可用 | 1/1 | 低 |
| 0ae14aa | DOC | 修正 Venus trace 构建状态 | 1/1 | 低 |
| 8019a3c | DOC | 空闲唤醒（未进 s2idle）验证 | 2/0 | 直接 |

**分布**：直接 4 / 低 23 / 中 14 / 高 7（合计 48）。

## 4. 冲突热点

| 热点文件 | 触碰且与 `e9d7367` 分歧 |
|---|---|
| `scripts/los23/native/pack-ack618-ufs-cloud.sh` | **23 / 48** |
| `HANDOFF-2026-12-06-ACK618-UFS.md` | 3 / 48 |

打包脚本是两条线共同修改点，**逐个 cherry-pick 会在该文件反复冲突**；建议按区间一次性处理，只解一次冲突。

我方 `9cb863f` 的 5 个文件：在基线 `e9d7367` 上**全部存在**（后续仍可 cherry-pick，需人工解冲突）；在 `ack618-usb-bugfix` 顶端**已被 `4d21780`（prune legacy recovery/kexec/NBD）删除**；48 个待评估提交均不触碰它们。

## 5. 初步建议（待 Gemini 复核）

- **直接同步**：以 `collab/tb371fc-bringup-20261207`（`e9d7367`）为统一基线；零分歧 4 个：`8019a3c` `be01f48` `36b9dd2` `01c2000`
- **谨慎评估（按区间而非逐个）**：Venus/Codec2 与 LOS23 多媒体整段（`2963934`…`01c2000`）功能连续，拆开易产生半成品；音频四扬 `30541ca` 与 `845da25`/`dd67e78` 有依赖，建议同批
- **先人工确认**：7 个高冲突 `30541ca` `845da25` `3164acb` `a596f87` `3c332db` `3e12f78` `dd67e78`；`3164acb`（38 文件/35 分歧）同时涉及显示、传感器、相机；指纹线 `a596f87`/`edcbb6d` 涉及 QSEE 与 RPMB，建议单独评审
- **跳过**：`collab/aosp17-qpr2-offline-prep` 的 2 个 AOSP 17 文档提交（本轮范围外）；`collab/camera-reproduction-20261206`（核心相机提交已在 bringup 内）

## 6. 待 Gemini 决策项

1. `536c0f1` 是否仍需保留为独立候选？若是，请提供 SHA 或补丁
2. 48 个提交：整段合入，还是按上表分批？
3. `pack-ack618-ufs-cloud.sh` 冲突以哪一侧为准（bringup / ack618）？
4. 我方 `9cb863f`（R108 恢复脚本）在基线上仍存在，是否保留进最终整合结果？
5. 指纹线（QSEE / RPMB / Goodix）是否纳入本轮，还是留作独立里程碑？
