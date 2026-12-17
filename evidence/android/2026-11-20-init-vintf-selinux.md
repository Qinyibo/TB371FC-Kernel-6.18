# 首阶段 init、厂商接口与 SELinux · 2026-11-20

样本沿用 [R5 与 OriginOS iter35 镜像基线](2026-11-20-offline-image-audit.md)。两侧 vendor 和 ODM 镜像的整分区 SHA256 与各自归档的来源记录相符。

## 首阶段启动

| 所见 | R5 | OriginOS iter35 |
| --- | --- | --- |
| ramdisk 的 `init` | 184,376 B，ARM64 ELF，包含 `magiskinit` 标记 | 1,596,456 B，ARM64 ELF，包含 `klog` 和 `/init.real` 标记 |
| 后续 init 文件 | `.backup/init.xz` 解压后 1,524,696 B | `init.real` 为 1,524,696 B |
| 后续 init SHA256 | `17ee4e0381cb675dab7cf46c6c92d756207e053863882a97db20a7ffbe34b6e5` | 相同 |

在两个同代启动镜像的 gzip/cpio 中读取文件并使用 `file`、`strings` 和 SHA256 核对。OriginOS 存档中的 `klog_init.v16.c` 有 `execv("/init.real", argv)` 调用，与镜像标记一致。这个比较验证了不同的首阶段入口与相同的基础 init 字节，实际执行顺序仍需来自同一镜像的运行证据。

## 厂商接口对照

以 `debugfs ls -p` 枚举 vendor/ODM 的 `etc/vintf`、`etc/vintf/manifest`、`etc/selinux` 和 `etc/init` 下的直接普通文件，并补查指定 HAL 库、fstab 和 build 属性。逐文件提取并计算 SHA256。

| 范围 | 对照结果 |
| --- | --- |
| vendor 164 个抽查文件 | 163 个字节一致，唯一变化为 `/etc/selinux/vendor_sepolicy.cil` |
| ODM 29 个抽查文件 | 28 个字节一致，唯一变化为 `/etc/build.prop` |
| VINTF | 30 个 vendor 文件和 9 个 ODM 片段分别一致，含 vendor device manifest 和 compatibility matrix |
| 关键 vendor 二进制 | Adreno GLES、`libgsl.so`、Kona gralloc、Vulkan、Kona primary audio 和 Qualcomm camera 文件分别一致 |
| SELinux | vendor CIL 不同，抽查的文件、服务、属性、hwservice context 文件一致。两侧 ODM 内预编译策略及 plat/product/system_ext 映射哈希侧车文件一致 |

组合比较优先跟踪首阶段入口与各 system 分区侧的策略映射。整镜像哈希差异还可能来自未抽查文件及文件系统元数据。当前证据覆盖上述普通文件与定点样本，尚无 `checkvintf`、合成策略编译或运行时装载结论。
