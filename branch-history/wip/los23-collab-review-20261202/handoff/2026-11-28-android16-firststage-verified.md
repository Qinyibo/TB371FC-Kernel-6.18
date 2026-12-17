# TB371FC Android 16 首阶段真机验收

2026 年 11 月 28 日，北京时间。真机为 `device01 / spinel / A 槽`。R108 交接到 `6.18.64-tb371fc-android16-firststage+` 后，原始 Android 16 首阶段 init 挂载 RAM 内的只读 ext4，切换根目录，并以 PID 1 把 `selinux_setup` 参数交给测试镜像内的观测程序。实际 SELinux 策略加载、第二阶段 init、Android ADB 和桌面仍待验证。

以下链接以本机 `artifacts/2026-11-28/android16-firststage-device01-73193d6/` 为基础。

| 轮次 | 真机结果 | 证据 |
| --- | --- | --- |
| `test-002` | 挂载 sysfs 和 selinuxfs 后通过首阶段初始化，loop0 只读挂载成功。切根时无法把原取证挂载 `/tb371fc-mounts/proc` 移入新根。 | [CDC](../evidence/2026-11-28/firststage/test-002/stage2-cdc.log) |
| `test-003` | 在独立挂载命名空间内卸除继承的 sysfs 和 proc，保留原命名空间中的 CDC 转发器及看门狗。init 越过切根，转发器收到的日志缺少观测程序标记。按预设时限返回 Fastboot。 | [CDC](../evidence/2026-11-28/firststage/test-003/stage2-cdc.log) |
| `test-004` | 观测程序直接写入从 initramfs 继承的 CDC 文件描述符。确认 6 个 UFS LUN、97 个块设备节点只读，loop0 只读，PID 1 收到 `selinux_setup`，根挂载为 `/dev/block/loop0 / ext4 ro,relatime,norecovery`。 | [CDC](../evidence/2026-11-28/firststage/test-004/stage2-cdc.log) |

`test-004` 的主机采集器在收到结果后提前关闭 CDC，接着等待 Fastboot 超时。后续只读查询确认同一台设备已返回 bootloader Fastboot（`is-userspace=no`）。已调整采集器，使其继续等待设备端重启标记或 Fastboot，最长保留原有的第二阶段采集时限。使用保存的 CDC 日志核对了验收匹配条件。主机脚本调整后尚未复刷。[`test-004` 主机日志](../evidence/2026-11-28/firststage/test-004-host.log) · [后续 Fastboot 记录](../evidence/2026-11-28/firststage/test-004/returned-fastboot-followup.json)

## 当前设备与构建

- 当前 `recovery_a` 为 `test-004` 候选，78,061,568 字节，SHA-256 `589d2239b387fa90e6e0a49cce050c93414ceb795853218c622c97fef4ef2529`。Fastboot 发送和写入均返回 `OKAY`。本轮分区写入范围为 `recovery_a`。[`test-004` 镜像清单](../evidence/2026-11-28/firststage/candidate-test-004/recovery.sha256) · [刷写记录](../evidence/2026-11-28/firststage/test-004/flash.log)
- 三轮使用相同的内核 Image、设备树与内核命令行；后两轮只更新 initramfs。构建脚本和源码在同一运行目录的 `tools-test-003/`、`tools-test-004/`，云端构建位于 `/hy-tmp/tb371fc-migration/runs/android16-firststage-device01-73193d6`。[`test-004` 载荷清单](../evidence/2026-11-28/firststage/candidate-test-004/stage2.sha256)
- 同机原始 `recovery_a` 整分区备份仍位于 `artifacts/2026-11-25/inputs/recovery-a-full-rollback.img`。SHA-256 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。本轮保留测试候选。

## LineageOS 23 输入

云端只读检查确认当前 GSI 为 2,685,145,088 字节，SHA-256 `c92d7d5f9962ebc2a93ff4ef4cd155aca254399687f6907593fbf6931c9991fe`。镜像包含真实的第二阶段 init、平台 SELinux CIL 和 framework VINTF 矩阵。其 `/vendor` 为空，`/odm` 仅有符号链接。完整系统候选还需选定并核验配套的 vendor、ODM 和 fstab，检查 VINTF 与 split sepolicy，再验证真实 init 的策略加载。历史 R5 与 iter35 归档证实存在 FCM 5、Android 11 vendor 和 4.19 专用模块，兼容性需按候选组合验证。[GSI 只读审计](../evidence/2026-11-28/firststage/los-system-audit.txt) · [历史厂商接口审计](../evidence/android/2026-11-20-init-vintf-selinux.md)

已从同机型 C17 清刷存档的离线 `super` 提取 `vendor_a`（899,739,648 字节）和 `odm_a`（15,138,816 字节）。实算哈希同时匹配清刷包清单和 11 月 19 日的真机读回。C17 vendor 声明 Android 11、FCM 5 和平台策略版本 `30.0`。使用 GSI 的平台、system_ext、product 策略及 30.0 映射，与 C17 vendor 策略合并做主机编译。ODM 预编译策略的平台侧车哈希与 GSI 不同。以 `secilc 3.8.1 -m -M true -G -N -c 31` 编译，退出码 254，第一处失败是 `vendor_sepolicy.cil:9189` 的 `atlasservice` 规则。C17 自带的 system_ext 明确声明该类型，GSI 本次编译的十份 CIL 缺少这个声明。这是当前 C17/GSI 组合的具体输入缺口。下一轮从改变 vendor 组合或移植对应的厂商服务及策略开始，再运行离线编译和 VINTF 检查。[C17 来源与哈希](../evidence/2026-11-28/firststage/c17-vendor-input.txt) · [编译日志](../evidence/2026-11-28/firststage/c17-input/policy/compile.log) · [C17 类型声明](../evidence/2026-11-28/firststage/c17-input/policy/c17-atlasservice.txt)

沿用 11 月 28 日本地拉取记录。当前分支 HEAD 为 `75f495d`，`origin/exp/native-display-6.18` 为 `9ae8564`，协作分支跟踪引用为 `6fe9d12`。第一阶段跟踪 Issue 的公开 API 请求返回 404，本轮以本地交接和实机证据为准。
