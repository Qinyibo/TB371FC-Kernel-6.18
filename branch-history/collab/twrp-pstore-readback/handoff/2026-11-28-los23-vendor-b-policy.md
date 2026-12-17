# TB371FC LineageOS 23 厂商策略验证

2026 年 11 月 28 日，北京时间。在 SSH 服务器将 LineageOS 23 GSI 的平台策略与 TB371FC 4.19 发布资产的 VNDK 30 vendor 策略合编，`secilc` 返回 0。真机 `test-005` 在 Linux `6.18.64-tb371fc-android16-firststage+` 上通过 `/sys/fs/selinux/load` 写入完整的 1,246,493 字节策略，观察到 `enforcing=0`，随后返回 bootloader Fastboot。

## 参考与构建

- 同机型上游发布标签 `tb371fc-final-20261010` 对应提交 `4416aa085a4d2889d08e80059af7b93dff8aa3fd`。上游记录的是 4.19 和 VNDK 30 vendor 的 Android 实机结果。另两份本地参考为 TB371FC 的 LineageOS 20 设备树和 LineageOS 22.2 GSI 补丁。其 fstab 和策略作为各版本参考。 [离线来源清单](../evidence/2026-11-28/los-4.19-sources.md)
- `vendor-b-final-erofs.img` SHA-256 为 `fc52e85c6259cc0e634a6f481a07e48daf459ca0abc9ca4ebfe913c60a57303f`。SSH 服务器复核了整镜像哈希。服务器上的 `fsck.erofs 1.4` 解码检查通过，编译的 `erofs-utils 1.8.10` 完整提取了 809,795 字节的 `vendor_sepolicy.cil`。macOS 上的 1.9.4 工具解压中断，留下的部分文件未用于编译。服务器额外安装了 autoconf、automake、libtool、liblz4-dev 及其依赖，用于构建 EROFS 工具。
- 使用同一份 LineageOS 23 GSI 策略、`secilc 3.3` 和 `-m -M true -G -N -c 31` 复测两套 vendor。C17 对照仍在 `vendor_sepolicy.cil:9189` 的 `atlasservice` 规则处失败。4.19 发布资产的两份 vendor CIL 均未引用 `atlasservice`，合编输出 SHA-256 为 `d6202533436daf5c474a42bede7b1aadb0d16022f477b7fa4ee96ab61eb20a97`。 [编译输入及结果](../evidence/los23/vendor-b-inputs.sha256)
- 云端工作目录为 `/hy-tmp/tb371fc-migration/runs/android16-firststage-device01-73193d6`。`vendor-b-audit/policy/` 存放合编输入和输出。`tools-test-005/` 存放真机候选构建脚本。`stage2-test-005/` 存放打包前载荷。

## 实机与后续边界

- `device01 / spinel / A 槽` 的 `recovery_a` 保留 `test-005`。镜像 78,475,264 字节，SHA-256 为 `298521215944e0c06100f878b8ce7fe2045d5b70454e939fee72d376492088f5`。Fastboot 的发送与写入均返回 `OKAY`。末态为同一设备的 bootloader Fastboot（`is-userspace=no`）。 [刷写日志](../evidence/2026-11-28/firststage/test-005/flash.log) · [设备末态](../evidence/2026-11-28/firststage/test-005/returned-fastboot.json)
- 本轮沿用相同内核 Image 与 DTB。测试 initramfs 使用只读 ext4 fixture，在原始首阶段 init 切根后由 PID 1 观测程序加载策略。命令行加入了 `enforcing=0`。实机记录也包含六个 UFS LUN、97 个只读块设备以及重启标记。 [串口日志](../evidence/2026-11-28/firststage/test-005/stage2-cdc.log)
- VINTF XML 核对显示 vendor 和框架均声明 FCM 5，该 GSI 的 FCM 5 内核条目列出 `5.4.61`；完整 `checkvintf` 兼容性尚待验证。真机已验证策略被内核接受，完整 LOS 的真实 `selinux_setup` 流程、enforcing、第二阶段 init 和 ADB 尚待验证。下一阶段需要把完整 GSI 和 EROFS vendor 通过现有授权范围内的只读载体交给 Android 首阶段。 [VINTF 声明](../evidence/2026-11-28/firststage/vendor-b-audit/vintf-declarations.txt)
