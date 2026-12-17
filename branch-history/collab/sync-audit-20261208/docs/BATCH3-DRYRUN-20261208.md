# BATCH 3 只读预演报告（2026-12-08）

- 基线：`collab/integrate-618-batch2` = `bff9ec2d6ae1bec2df63774ec3f2e5eee6bb452c`（第 1+2 批已锁定）
- 源：`origin/collab/ack618-usb-bugfix` = `233fd5a`（注意：分支已前进，Gemini 先前引用的 `6261c8f` 是其祖先）
- 范围：`git rev-list origin/collab/ack618-usb-bugfix ^bff9ec2` = **52 个提交**
- 方法：临时 detached worktree（`wt-batch3-dry`，已删除）内 `git cherry-pick -n` 累积预演 +
  `git merge-tree --write-tree` 双通道交叉验证；**未刷机、未触碰任何既有协作分支、主工作区保持干净**
- 预演策略沿用第 1/2 批：热点文件 `scripts/los23/native/pack-ack618-ufs-cloud.sh` 与
  `HANDOFF-2026-12-06-{ACK618-UFS,VENUS-HEVC}.md` 全程按住基线版本，`docs/PORTING/70-*` 按选项 b 丢弃

## A. 52 个未合入提交的归属

| 归属 | 提交 |
|---|---|
| 第 2 批已完整落地（4） | `30541ca` `1f055fe` `845da25` `dd67e78` |
| 第 1 批热点摘取、非热点已在基线（5） | `6261c8f` `41f5e98` `214f6cd` `ffbb6da`（仅 Vulkan 删除为禁动项）`3c332db` |
| 第 1 批热点摘取、非热点已在基线（外设 3） | `e166d07` `a612251` `6861905` |
| **第 3 批候选（40）** | 见 B 节 |

`4d21780`（prune 旧 recovery/kexec/NBD，2170 文件 / −473133 行）**已是 `bff9ec2` 的祖先**
（`merge-base --is-ancestor` = YES），其删除早已在基线内，**第 3 批不存在误删我方脚本的风险**。

## B. 40 个候选的只读预演结果

| 结果 | 数量 | 提交 |
|---|---|---|
| 干净落地（热点文件已按住） | **22** | `3164acb` `ea56983` `bb20623` `e80ef1d` `ca4cab3` `c88b885` `6b56e08` `d971860` `a596f87` `4ba948e` `d46deed` `4971905` `d53c201` `eee074b` `edcbb6d` `027b71d` `1518a50` `8019a3c` `2d8afac` `75af1d0` `a9f1ea5` `233fd5a` |
| NOOP（载荷全在热点文件/doc 70 内） | 9 | `2963934` `be14b59` `1663e75` `37964c8`（按住后无残留）；`259f560` `be01f48` `f3e2d60` `0ae14aa` `4e76146`（基线已逐字节相同） |
| 真实冲突（Venus Soong / DMA-BUF 链） | 9 | `36b9dd2` `c65037f` `a7fa326` `639c628` `71406f4` `3e12f78` `01c2000` `af46050` `c5ad69d` |

热点文件：40 个候选中 **14 个触及热点文件，13 个冲突**，仅 `ea56983`（后摄 S5K4H7 DTB 块）可干净落地。
预演结束时热点文件与 `bff9ec2` **逐字节相同**。

## C. 会破坏 `bff9ec2` 现有基线的高危项

| 提交 | 破坏内容 | 等级 |
|---|---|---|
| `3164acb` | 热点文件内**整段删除** `tb371fc-sensors-coldboot.sh` 与 `vendor.tb371fc_sensors_coldboot` service（即第 1 批自 `41f5e98` 摘取并保留的 SLPI SEE 冷启动 41 传感器自恢复）；另把 persist 改 `ro` 挂载、sensors registry 改指向 `/dev/sns_reg_rw`、initramfs `wrem` 8→80 + `usleep` | **高危** |
| `1663e75` | 热点文件内**删除整个 C2 V4L2 部署块**（`$C2_DIR` staging、`android.hardware.media.c2-v4l2.xml` VINTF 片段）并把 `ENABLE_C2_V4L2` 默认改 0 —— 直接推翻第 1 批 `6261c8f` 的 Venus/Codec2 整合 | **高危**（按住后 NOOP，未落地） |
| `a596f87` | 把 `android.hardware.biometrics.fingerprint@2.1-service.rc` / `.xml` **两行重新加回** crash-service `rm -f` 列表 —— 撤销第 1 批刻意做的偏离（`41f5e98` 摘取时已剔除这两行以避免第 3 批耦合） | **高危** |
| `edcbb6d` | `tb371fc_qseecom_compat.ko` 由基线 35,416 B（来自 `c6e2bcd`）**替换为 355,328 B**（10×）；`.c` 同步 +34/−2。基线版本与 `3c332db`→`edcbb6d` 链存在漂移 | 中危（二进制替换） |
| `233fd5a` | 重写 `scripts/los23/host/make_super_and_vbmeta.py`（167+/160−，基线来自 `05376fb`）；热点文件顶部新增"缺指纹载荷即 `exit 1`"，`OUT_DIR` 改 `mktemp` | 中危 |
| `6b56e08` / `2963934` / `be14b59` / `d971860` / `37964c8` | 载荷全部在热点文件内（PM8150L 闪光灯 DTB、qdgralloc/omx32 移除、VINTF 去 omx、CrOS Gralloc0 shim 覆盖 `gralloc.kona.so`、`media.c2.hal.selection=aidl`），与第 1 批 Venus/C2 与图形栈保留红线重叠 | 中危 |
| `ca4cab3` / `6b56e08` | 覆盖后摄校色源 `tools/camera/s5k4h7-rawcal/tb371fc_camera_provider_rear_color.cpp`（合计 +47/−2）、`fit_rear.py`、`tb371fc-rear-chart-dump.c`（基线来自 `0df6af2`） | 中危（相机校色） |

## D. 重复 / 已在基线的内容（无需再合）

- `3164acb` 的 33 个非热点文件（`tools/camera/hi1339-rawcal/*`、`tools/camera/s5k4h7-rawcal/*`、
  `tools/sensors/*`、`docs/CAMERA-DIRECT-BOOT-CHECKPOINTS.md`、`patches/sensors/0002-*`）**已逐字节存在于基线**；
  真正新增仅 3 个：`docs/PORTING/67-*`、`evidence/android/2026-12-06-dpu-144hz-*.txt`、
  `patches/tb371fc/0014-drm-msm-dpu-raise-sm8250-max-bw-high-for-144hz.patch`（纯补丁文件，打包脚本不应用）。
- `ea56983` / `ca4cab3` **不是重复**：基线热点文件内**完全没有相机 DTB 块**（仅 1 处 `group ... camera`），
  `ca4cab3` 的 73 个 `tools/camera/**` 文件在基线中全部 ABSENT。相机链属真正新增。
- `2963934` / `be14b59` / `1663e75` / `37964c8` **不是重复但等价于无**：其 los23 "移除 qdgralloc/omx32" 等
  全部是打包脚本内的 `rm -f`/`sed`，没有独立文件，按住热点文件后即 NOOP。
- Venus Soong / DMA-BUF 链 9 个提交与基线**同号文档/脚本重复且有漂移**：
  `docs/PORTING/77|79|80-*`（基线来自 `f4e6b5c` / `eab7cbe` / `37bdcaa`）、
  `scripts/los23/host/VenusMediaCodecProbe.java`（`c61fa33`）、
  `scripts/los23/native/sync-venus-soong-mirror.py`（`08b7ae3`）、
  `stage-venus-soong-archive.sh`（`0032b8f`）、`diagnose-venus-soong.sh`（`f4e6b5c`）。
- `259f560` `be01f48` `f3e2d60` `0ae14aa` `4e76146` 单独应用后树与基线完全相同（NOOP）。

## E. 需 Gemini 裁决的清单

1. **`3164acb` 是否允许删除第 1 批的 `tb371fc-sensors-coldboot.sh` / `vendor.tb371fc_sensors_coldboot`？**
   它换来的是 9ms fast coldboot sensors（registry 改 `/dev/sns_reg_rw` + persist 只读）。取舍需明示。
2. **`1663e75`（删 C2 V4L2 部署块、`ENABLE_C2_V4L2` 默认 0）是否维持第 1 批"不整笔 cherry-pick"的裁定？**
   本次预演它已被按住 → NOOP，等价于继续排除。
3. **`a596f87` 把两条 `android.hardware.biometrics.fingerprint@2.1` 加回 crash-service `rm -f` 列表，
   即撤销第 1 批的刻意偏离 —— 是否接受？** 若不接受，需在一次性热点整合时手工剔除这 2 行。
4. **`6b56e08` `2963934` `be14b59` `d971860` `37964c8` 这 5 个 los23 提交，载荷 100% 在热点文件内。
   是否按"热点文件一次性整合"处理？** 若处理，`d971860` 的 CrOS Gralloc0 shim 会覆盖 `gralloc.kona.so`，
   需与"图形栈/Vulkan 维持基线不变"红线一起裁决。
5. **`edcbb6d` 用 355 KB 的 `tb371fc_qseecom_compat.ko` 覆盖基线 35 KB 版本，是否接受二进制替换？**
   同时 `3c332db` 的 `.c` 改动在第 1 批只摘了 2 行 chmod，未落地，链路存在缺口。
6. **`233fd5a` 重写 `make_super_and_vbmeta.py`（167+/160−）并在脚本顶部加"缺指纹载荷即 exit 1"，是否接受？**
7. **Venus Soong / DMA-BUF 链 9 个提交（`36b9dd2`…`c5ad69d`）与基线重复且有漂移：整段跳过，还是以第 3 批版本覆盖基线？**
8. **`027b71d` 的实质内容（BT A2DP `DEVICE_VERIFIED` + 2026-12-07 外设汇总）位于被按住的
   `HANDOFF-2026-12-06-ACK618-UFS.md` 内，预演后只剩 Goodix handoff 20 行。是否单独摘取该段落？**
9. **`a612251` 残留：`tools/bringup-20261207/fastcharge-smb1396/tb371fc_smb1396_pps.c`
   （基线来自 `0acc58c`，漂移 38+/133−）是否补入第 3 批？**

## F. 若按当前预演方案落盘第 3 批

- 非热点：22 个提交可一次性干净落地（相机链 + Goodix/QSEE/RPMB 链 + 电源/唤醒证据 + UFS 稳定性审计）
- 热点文件：需 1 个一次性整合 commit，合并 13 个冲突提交的意图，并显式处理 C 节 4 项高危
- 建议顺序：`ea56983` → `bb20623` → `e80ef1d` → `ca4cab3` → `c88b885`（相机）→
  `a596f87` → `4ba948e` → `d46deed` → `4971905` → `d53c201` → `eee074b` → `edcbb6d` → `027b71d`（指纹/QSEE/RPMB）→
  `3164acb`（显示/传感器）→ `d971860` → `6b56e08`（los23）→ `1518a50`/`8019a3c`/`2d8afac`/`75af1d0`（证据）→
  `a9f1ea5` → `233fd5a`（UFS 稳定性）
- 预演已确认：热点文件与两份 HANDOFF 全程未被改动，`docs/PORTING/70-*` 未重新引入
