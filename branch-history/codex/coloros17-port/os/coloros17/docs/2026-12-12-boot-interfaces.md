# 2026-12-12 启动接口对照

本轮状态为 `BUILD_ONLY`。首刷候选尚未生成。未修改冻结标签、通用内核、原版 OTA 或设备分区。

## 输入与验证

- 正式分支为 `codex/coloros17-port`。进入时为 `85760476c`，相对本机的 `origin/codex/coloros17-port`（`3dc6d4281`）领先 13 个提交，差异限于 `os/coloros17/`。GitHub HTTPS、GitHub API、codeload 和 SSH 443 均连接超时。两个第三方只读镜像分别出现低速超时和要求认证，本轮没有向镜像提供凭证。远端当前提交未能核实。
- 按 `prepare.py` 重新从 OTA 重建 `product.img`。SHA-256 为 `4597cad6d5b869e2ace1f88ffa48ca48237694520ec244e237d3f0dba595a3f1`，匹配 payload 声明。另按 payload 校验既有 `system`、`system_ext`、`product`、`vendor`、`my_product`、`vendor_boot` 缓存。
- Full V3 归档 SHA-256 匹配 `ae1bb8d4…`。LOS v3 的 `boot_a`、`dtbo_a`、`super` 及 raw vendor 分别匹配 `afe7fb4c…`、`45fc5e32…`、`633bfa1f…`、`86c55471…`。本轮未重复回解 Full V3。
- 本地证据位于 `artifacts/2026-12-12/coloros17-prepared/`。包含 `INPUTS.json`、`INTERFACES-ELF.json`、`policy/` 编译输入和日志。目录已被 Git 忽略。报告可用[离线入口](../scripts/README.md)重建。

## First-stage mount 和数据边界

现有 LOS super 只有 `system_a`（ext4）和 `vendor_a`（EROFS）。ColorOS 的 `system`、`system_ext`、`product` 都是 EROFS，且实际承载 framework、APEX、应用和权限配置。首个 ColorOS 分区组合需要显式处理这三个系统分区。ColorOS fstab 还使用 `my_*` 路径给 `/product` 和 `/system_ext` 提供应用、库、权限和 framework 覆盖。先审计被调用的覆盖条目，再决定是否合并资源或添加逻辑分区。供体的物理分区链和 AVB 公钥没有进入目标构建。

| 项目 | TB371FC 已验证输入 | ColorOS 供体配置 | 处理 |
| --- | --- | --- | --- |
| `/metadata` | ext4 | f2fs | 保留 TB371FC 的文件系统 |
| `/data` | f2fs，FBE v2，普通 metadata encryption，密钥目录 `/metadata/vold/tb371fc/metadata_encryption` | f2fs，`inlinecrypt_optimized+wrappedkey_v0`，metadata encryption 使用 wrapped key，密钥目录 `/metadata/vold/metadata_encryption` | 验证 C17 vold 能读取 TB371FC 配置。禁止沿用会改变现有加密格式的条目 |
| `/system` | ext4 | EROFS | 从候选镜像确定挂载类型，并核对 AVB 链 |

## VINTF 与直接 ELF 依赖

以下是源镜像静态清点，尚未运行完整组合的 `checkvintf`。TB371FC device manifest 的 FCM 为 5，device matrix 请求 vendor NDK 30 和 system SDK 30。ColorOS 的 system manifest 列出 SDK 30，system_ext manifest 只声明 VNDK 31–34。审计目录中的三个目标系统分区均未发现 VNDK 30 APEX。供体 sun manifest 的 FCM 为 202404。历史 C17 交接的 VNDK 30 APEX 本机仍在，SHA-256 为 `f3c03c5cdfb8a1c1d92768dfc87d3526fa229fc4904a984da79ead97b3b7f6bd`。其 payload 在历史记录中通过 AVB 签名与 hashtree 检查。这份 OTA 的 apexd 信任、可用的 linker namespace 和实际符号兼容性仍待验证。Full V3 仅通过相机 ABI 条目提供两个 VNDK 30 样本库。

| 接口 | TB371FC LOS v3 vendor | ColorOS 供体 vendor | 适配边界 |
| --- | --- | --- | --- |
| Gatekeeper | HIDL 1.0，`IGatekeeper/default` | AIDL，`IGatekeeper/default` | 检查 Android 17 客户端回落路径。沿用配套 TEE/RPMB 实现 |
| KeyMint | AIDL 4，远程配置组件 3 | AIDL 3 | 检查客户端和 Keystore ABI。保持 TB371FC 已有的密钥与硬件行为 |
| Composer | DRM HWC3 AIDL 4 | QTI HWC3 AIDL 3 | 实机需验证 SurfaceFlinger 与 60/120/144 Hz，HWC ELF 直接依赖 Composer V4 NDK 和 `libdrm.so` |
| Allocator / Mapper | Allocator AIDL 2，Mapper 5 `minigbm` | Allocator AIDL 2，Mapper 5 `qti` | 保留 minigbm 并验证 native handle 和缓冲分配 |
| Codec2 | AIDL 1，`IComponentStore/v4l2` | `default` 和 `default2` | 逐项分辨 framework 枚举和 QTI 专属使用者 |
| Camera / Audio | Camera HIDL 2.4，Audio HIDL 6.0 | Camera AIDL 2；QTI/Oplus 音频服务 | 复用硬件实现前先验证客户端 ABI 与策略 |

从 LOS v3 raw vendor 读出的 Codec2 组件哈希为 `1b5ce456b7bf8b2e780acebd7a76eb4cd1b9d3163224ccbf0a12f0638d985bdc`。服务及组件均为 AArch64。直接依赖包含 `android.hardware.media.c2-V1-ndk.so`、`libcodec2_aidl.so` 和 `libcodec2_vndk.so`。旧 LOS 脚本将服务从 vendor 复制到 `/data/misc` 再启动。C17 需要重新验证持久服务路径、域切换和 linker namespace。现有 ELF 清点还没有解析传递依赖与运行时 `dlopen`。

## SELinux 编译对照

TB371FC vendor 含 `vendor_sepolicy.cil` 和 `plat_pub_versioned.cil`，声明策略版本为 30.0，不含预编译策略。当前 ColorOS system、system_ext 和 product 的映射目录都没有 30.0。历史 C17 交接当时已有这份映射，不能直接重放交接中的 VINTF XML 修改。

从已归档 LOS system 提取的 `30.0.cil` 和 `30.0.compat.cil` 分别为 `cce8ac98…` 和 `2b401983…`。旧 host libsepol 3.8.1 不认识 `functionfs_seclabel`。固定 ACK 源码中存在该 capability。本机改用 Debian 源镜像提供的 libsepol 3.12 和 secilc 3.12 复测，源码归档哈希分别为 `f9dfe54886e4ed171568ffda2a3592312191fa6c021aa50523c626fbc9e30c77` 和 `24061708af8636d0538c4e2da6ea8dba62239b1faffb3ff7dab08d5e3dbe3333`。

将目标三份平台策略、LOS 映射和 TB371FC vendor 策略放在同一目录后，严格对照使用下面的命令。它是本机静态编译试验，Android 17 init 的完整输入组合仍需单独核实。

```sh
secilc -m -M true -G -c 33 -o trial.bin -f trial.contexts \
  plat_sepolicy.cil los-30.0.cil los-30.0.compat.cil \
  system_ext_sepolicy.cil product_sepolicy.cil \
  plat_pub_versioned.cil vendor_sepolicy.cil
```

严格编译返回 255，记录到 315 条 `neverallow` 失败，其中包括 Oplus `wificond` 注册旧 Wi-Fi keystore 服务和平台 `vold` 调用旧策略禁止的 Binder 目标。单独加 `-N` 的诊断编译能生成二进制，说明这一组试验输入能解析并组合。诊断结果未进入构建路径，也没有改变系统的 enforcing 状态。旧 LOS 样本在同一严格条件下也出现 ptrace 断言冲突。下一步应分开确认继承的旧约束和 C17 新冲突，并核对 init 实际如何选取、编译和加载策略。

## 当前构建边界

M0 已补齐首阶段挂载、VINTF 和 SELinux 的关键差异。运行时依赖和完整厂商功能仍需逐项验证。M1 已具备可重复的输入准备和静态审计，尚无完整镜像打包入口。M2 仍为 `UNKNOWN`。本机继续处理小文件、清单和适配脚本。完整 `super` 打包安排在空间足够的 SSH 主机，沿用已验证内核产物。只有发现必须修改内核或模块的证据后才安排重编。
