# 2026-12-12 · device-01 · M4 检查环境

设备按相邻项目 los-preflight/identity 记录的唯一序列号选择。实机为 TB371FC，槽位 _a，内核 6.18.65-tb371fc-android16-firststage+，启动完成的系统是 LOS。没有重启和写分区。ADB 默认 UID 为 0。临时检查程序在加载候选库前清除附加组并切换到 GID/UID 2000，日志首行是 probe_uid=2000。该操作不等同于修改 adbd 或 SELinux 域。三次检查均清理了各自的临时目录，设备序列号未放入 Git。

## 数据与存储

- 现机 /metadata 为 ext4，/data 为 dm 设备上的 f2fs。ro.crypto.state=encrypted，ro.crypto.type=file，ro.crypto.metadata.enabled=true。ro.crypto.dm_default_key.options_format.version=2，ro.crypto.volume.metadata.method=dm-default-key，ro.crypto.set_dun=true，ro.crypto.volume.filenames_mode=aes-256-cts。
- /vendor/fstab0 的 SHA-256 为 b58ff939c1823ed35f4126782ed193d4c877963eb2ce2bdf0c6efb4b5bb9f6a2。与 M3 的 fstab0、etc/fstab.tb371fc 和 etc/fstab.qcom 相同。确认 /metadata/vold/tb371fc/metadata_encryption 目录存在，没有读取密钥。M4 仅移除了这三份文件内的 formattable，并同步去掉 boot ramdisk 和 DT 的 metadata 格式化标记。
- 不存在 /dev/block/by-name/hybridswap。供体 product 内的 init.oplus.nandswap.rc 在启动时尝试操作这个分区并删除 /data/nandswap。M4.1 关闭这一入口和三个默认属性。原有持久属性仍可能覆盖默认值。未在设备上执行相关脚本。
- 移除自动格式化选项不能阻止 Android 首次启动修改数据库、密钥状态或其他 /data 内容。现有 LOS 数据在 C17 上能否解密仍未知。

## VINTF A/B

输入为候选镜像的 58 个 XML，C17 libvintf 与当前设备的运行时信息。两轮候选 XML 唯一差异是 vendor/etc/vintf/manifest.xml 的 kernel target-level。设备 target-level 始终为 5。C17 compatibility_matrix.202604.xml 声明 6.18.0 的级别为 202604。日志中的 FS -2 包括设备没有的 ODM 清单和未生成的运行时 apex-info-list.xml。没有借用运行中 LOS 的 VINTF 清单或生成虚假的 APEX 激活信息。

| 输入 | 仅清单 0 | C17 vintf 参数 -2 | C17 JNI 参数 -6 | 全部标志 -1 |
|---|---|---|---|---|
| 内核级别 5 | 0 | 1，6.18.y 至少要求 202604 | 未测 | 未测 |
| 内核级别 202604 | 0 | 0 | 0 | 1，AVB 0.0 与 1.0 不匹配 |

参数由供体 system/bin/vintf 和 system/lib64/libvintf_jni.so 调用处核实，见 vintf-jni.json。参数测试直接调用 VintfObject::checkCompatibility。没有执行 Java 系统服务或原始 checkvintf 主机工具。日志副本移除了行末空白。

现机 ro.boot.verifiedbootstate=orange，没有提供 ro.boot.vbmeta.avb_version。只读检查 vbmeta_a、vbmeta_system_a 前 65536 字节，两者 SHA-256 同为 bd78efde32d4ed558ac6a287ed178ebefc51f8657c44a6a81a22665345543707。avbtool 解析到 AVB0，最低 libavb 1.0，算法 NONE，flags 3。头部最低版本不能作为运行时报告版本。保留原 C17 AVB 1.0 要求，未变更 vbmeta、启动链或安全设置。
