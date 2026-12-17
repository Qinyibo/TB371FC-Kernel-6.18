# TB371FC · 原生 UFS Android 启动协作基线（test-281）

从分支 `collab/ufs-native-281` 接手。代码基线是
`c9ab7164817ee24c2c6db39209a3cbbbabb455bb`；不要从含后续音频实验的分支 HEAD 取启动镜像。
这套组合在 TB371FC/spinel A 槽、R108 ABL、原 TWRP 上实测。
[仓库内的原始验收记录](../../../evidence/android/ufs-native-276-physical-fbe.md)。

## 下载和核对

[私有 GitHub 预发布 ufs-native-test-281](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/releases/tag/ufs-native-test-281)
提供严格配对的两个附件和 `SHA256SUMS`，下载后可用 `sha256sum -c SHA256SUMS`：

| 文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `test-281-native-fast-persistent.img` | 100663296 | `ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112` |
| `dtbo-274-entry2-for-281.img` | 25165824 | `c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372` |

DTBO 是 **274 的 entry 2**，不是 270 的同名控制镜像。不提供整包刷机、其他槽位或低级引导文件。本包不含物理 `userdata` / `metadata`、测试 PIN 或密钥，以及整机 `super`。boot 内沿用的空白 ext4/RAM 诊断 fixture 不是机内数据分区备份。

## 接手边界

- 这是 Android 16 / LineageOS 23 的原生 UFS 启动迁移基线，不是独立 ROM。system/vendor 要和本项目已经用于 UFS 的载荷配套。 [192 安装及已确认的载荷前缀摘要](../../../evidence/android/ufs-native-192-194-install.txt)；其中是当时核对的安装记录，不是说 281 二进制包含 system/vendor。现有 ROM 或其他 system/vendor 组合未验证。
- `normal` 只打开已正确初始化的、由该设备自己生成的兼容 FBE 测试卷。数据挂载不带 `formattable`。不要用别人的数据或密钥，也不要对现有用户数据尝试初始化。尚未具备对应卷、正确载荷、独立恢复通道和本机原件时，先在主机复现构建，不刷。
- 已验证普通启动后从机内 UFS 挂载实体 metadata 和 F2FS/dm userdata、PIN 前 CE 不可读、解锁后 CE 恢复且数据留存。Fastboot 重启应答到系统完成为 47.42 s / 45.54 s（两轮）。
- 仍是 Permissive/诊断构建（含 RAM misc/PDB，非正式发布）；USB 可靠性、拔线冷启动、物理触控/实测高刷、Enforcing 都不算通过。先在本机保存并验证可用的同机原始回退件、独立 TWRP/bootloader 通道和电源条件。

## 构建

`stage-storage.py` 是从匹配的 273 解包目录生成 276 里的物理 fstab/guard 调用与 vendor overlay 配置的原始源码，不执行刷机；`verify-vendor.py` 是配套对照。可移植 281 重组命令（以 Linux / WSL 和能重建 cpio 设备节点的环境执行）：

```sh
bash tools/ack-workflow/ufs-native-281/rebuild-281.sh \
  /path/to/test-276-normal.img /path/to/test-277-normal-no-dsi-delay.img \
  /path/to/gen_init_cpio /path/to/aosp/unpack_bootimg.py /tmp/test-281-native-fast-persistent.img
```

脚本固定输入摘要，从 276 normal 保留存储 guard、实体 fstab 和 vendor overlay，
在 init 中加入 Android FunctionFS 延迟绑定，用 277 的 4 KiB boot-v2 头与无 DSI 延时参数重打。
不执行任何设备命令。只有最终镜像完全匹配实测摘要才输出。
准确的 Image 原始 SHA-256：`bcae3867256e4e648f29e1994c88e1ce32d0b2fa9d0f9cb2809bf9aafe65352a`；
boot 封装内带追加数据的 kernel payload：`88c4e050690c3d4c7fcc6535e584b09831858adcce7455280216d73a8ae6c6bb`。

预发布的 `ufs-native-281-rebuild-inputs.zip` 另含两份已固定哈希的中间镜像（仅构建输入，**不要拿来刷**）。
`unpack_bootimg.py` 来自 AOSP mkbootimg（需要同目录的 Python 包依赖）；`gen_init_cpio`
可从对应 Linux 6.18 内核树的 `usr/gen_init_cpio.c` 构建。脚本记录原工具指纹；不同主机编译的
工具哈希可能不同，但发布镜像的最终 SHA-256 必须一致。已在 Linux/WSL 用本说明所列的输入重跑，输出逐字节匹配。

后续排障：[息屏／唤醒、四扬声器、USB-C redriver 参考与取证](../../../docs/PORTING/TB371FC-281-SUSPEND-AUDIO-USB-REFERENCES.md)。
