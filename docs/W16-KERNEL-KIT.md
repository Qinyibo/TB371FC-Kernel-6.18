# TB371FC · W16 内核开发资料

[下载 W16 资料包](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_W16_Kernel_Kit.zip) · [核对 SHA-256](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_W16_Kernel_Kit.zip.sha256) · [RC2 安装指南](install/zh.md)

适用于小新 Pad Pro 12.7 2023，TB371FC / spinel / SM8250-AC，AOSP 17 QPR2，ACK 6.18.65。
刷机用独立的 RC2 包。本包只在 Linux 主机上校验、准备和构建。不要把 Image.gz、裸 DTB 或模块文件直接当作 boot 镜像刷入。

## 从哪里看起

| 文件 | 用途 |
| --- | --- |
| linux-6.18.65-w16.tar.gz | 实际 W16 构建工作树的内核源码快照，已含当时合入树内的改动，解压到 src |
| tree.sha256 | 源码快照中 91,830 个普通文件的摘要，在应用额外补丁前核对 |
| w16.config | W16 的完整 .config，已与 boot 内核的 IKCONFIG 对照 |
| Module.symvers | 构建时留存的组合符号表。16,266 个内核本体导出符号均与 W16 的 vmlinux.symvers 对应 |
| Image.gz | 从实际构建产物核对过的内核压缩段。用于比较编译结果 |
| board.dtb、board.dts | 从 W16 boot v2 取出的 DTB 与反编译文本。用 dtc 重编后原始摘要一致。原来的分层 DTS、DTSI 和注释无法由此还原 |
| usb-role | 定稿镜像里的 tcpm.ko 还用到三份增量补丁。按文件名顺序应用一次，构建脚本会处理 |
| oot | 已验证独立重编的充电上报、SMB1396 和 CTN730 三项外置驱动 |
| modules.tsv | 定稿镜像内 106 个 boot 模块和 15 个 vendor 模块的安装摘要、Build ID 与导入检查 |
| overlay.ko | 单独重编的 OverlayFS 模块，未放进平板安装包，未在平板上加载 |
| rebuilt.sha256 | 已核对过的二进制输出摘要，用于复建后比较 |

## 在 Linux 主机复核

请先完整解压外层 ZIP，保留里面的源码 tar.gz。以普通用户进入本目录。路径应位于支持大小写和符号链接的 Linux 文件系统，尽量使用短的纯英文路径。

只检查下载完整性可运行下列命令。系统已经安装 dtc 时还会比对设备树。

```sh
sh build.sh verify
```

准备新工作目录并验证目标内核配置。下面两种构建模式任选其一，每次都要指定尚不存在的目录。

```sh
sh build.sh prepare /work/tb371fc-config
```

准备源码、构建内核和模块，最后对照已知摘要。

```sh
JOBS=12 sh build.sh all /work/tb371fc-w16
```

编译机需自行准备 Android Clang r596125（22.0.2，15682573）、LLVM 工具、pahole 1.22、make、flex、bison、patch、tar、gzip、dtc、libelf、OpenSSL、pkg-config、Python 3 和常用内核构建依赖。请让目标 Clang 优先出现在 PATH。历史主机构建工具为 LLVM 21，可用 HOSTCC、HOSTCXX、HOSTLD 分别指定。未打包编译器。预计需要至少 25 GB 可用空间。

原始构建采用 /build/src 和 /build/out，以及固定时间、版本、构建用户名、主机名及调试路径映射。脚本使用新目录并保留对应映射。路径、工具链、调试信息或签名差异都可能影响 Build ID。若摘要不一致，请先对照输出，不要自动替换设备上的文件。

## 板级与充电定位

- USB 角色、协商及电源控制看 src/drivers/usb/typec/tcpm/，包括 qcom/ 子目录和 usb-role 的三份补丁。控制器看 src/drivers/usb/dwc3/，转接开关看 src/drivers/usb/typec/mux/。
- 电量计看 src/drivers/power/supply/mm8013.c。充电状态上报和 SMB1396 分别在 oot/charge 与 oot/pps。定稿保持 PPS enable=0，本包没有调整充电电流或温控策略。
- 无线看 src/drivers/net/wireless/ath/ath11k/。面板和背光看 src/drivers/gpu/drm/panel/ 与 src/drivers/video/backlight/。
- 设备树的回编输入是 board.dts，输出应与 board.dtb 相符。它与发行版独立的 dtbo_a.img 用途不同。
- 模块版本字符串沿用了 6.18.65-tb371fc-android16-firststage。Android 版本应从系统构建号 CP4A.261205.010 和 SDK 37 判断。

## 已验证范围

- 用空配置输出目录运行 olddefconfig，结果与 w16.config 对应。用原编译环境的隔离副本重放 W16 增量构建，Image.gz 和配置与已知产物一致。
- 从源码重编后，tcpm、qcom_pmic_tcpm、tb371fc_charge_report、tb371fc_smb1396_pps 和 tb371fc_ctn730 五个模块按原流程移除调试信息，结果与镜像内对应模块一致。
- 逐个核对实际模块的 6,904 条版本记录，均能在内核本体或随包模块导出中找到对应值。组合表单独缺少的闪光灯符号由已装的 led-class-flash.ko 提供。modules.tsv 最后一列仅指当时工作区中能直接用 Build ID 对上的中间件路径，空白并非加载失败。
- CONFIG_OVERLAY_FS=m。overlay.ko 的 216 条版本记录均匹配 W16 内核本体，模块没有额外的模块依赖声明。静态匹配无法验证实机加载和实际挂载。没有对系统增加任何运行权限。
- 没有在完全空白环境从头编译全部 121 个模块，也没有对所有外置驱动建立逐个源码来源映射。本资料不包含完整的 Android 用户空间构建树、全部厂商源文件或工具链环境，不可据此宣称已经能从零重建整套 ROM。
- 源码保留原树的 COPYING、LICENSES 和文件头。两项上游自测密钥样例未随包分发，分别是 tools/testing/selftests/sgx/sign_key.pem 和 tools/testing/selftests/net/ovpn/data64.key。未包含个人证书、账号、用户分区和调试授权。

原版镜像与项目记录见 [TB371FC-Kernel-6.18 公开发行页](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)。RC2 另含首装所需的 vendor 配置修订。
