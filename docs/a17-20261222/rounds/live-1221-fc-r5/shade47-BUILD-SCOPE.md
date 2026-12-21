# 独立编译 SystemUI 的边界

在救援 WSL 已核对的独占锁内，以普通用户、只读输入、私有挂载和网络命名空间、原生 nsjail、Ninja -j4 构建。项目是 tb371fc-trunk_staging-userdebug，使用公开 android17-qpr2-release。frameworks/base 提交 008444ab4b0b846a884dcbe6de97d8d5cd4e7451。平台配置 CP4A.261205.010，SDK 37 DEV。工作树来自多个已记录的仓库和板级来源，未证实与平板所有模块逐字节一致。没有更新系统、指纹、厂商库或安全策略。

## 可复核的构建问题

- 设备层 Gatekeeper 直接依赖 KeyMint V1，平台同个依赖图由 Gatekeeper V1 导入 KeyMint V6。隔离树通过平台现成的 keymint_use_latest_hal_aidl_ndk_shared 消除版本分叉。只处理编译依赖，未修改 Gatekeeper 源码或实装。
- base42 完成 Soong 图生成，Kati 报两条规则重复生成 vendor/lib64/libion.so。base43 用 --soong-only 复现于 Ninja。Soong cc/library.go 的 overrides 从 PRODUCT_PACKAGES 排除默认项，不能禁掉被覆盖项所有安装动作。检查 99,889 个不同目标，发现两个重名路径。没有关闭重复输出检查或使用 ALLOW_MISSING_DEPENDENCIES。
- 实机 /system/lib64/libion.so 和 /vendor/lib64/libion.so 的 ELF 已按 USB 与 TLS 核对，见 ion-elf.json。板级文件导出四个接口、引用 ioctl，/dev/ion 字符设备存在。系统实现导出十三个接口，所查 ioctl 路径不存在。AOSP 的 ion.c 为返回失败的桩，两者不可混装。单编 SystemUI 时暂时把板级库声明为不单独安装，保持源文件、模块名和依赖可检查。
- base44 排除第一处后，Ninja 报 vendor/lib64/hw/fingerprint.default.so 重复生成，另一次扫描证明第一处已消失。第二处来源为 hardware/libhardware 示例和 tb371fc.fingerprint.hwlink。平板 PHOTO25 采用的 Goodix 文件 SHA-256 为 9a1fed93cb87c9e7519264364c23b14b5b1277e3d334bf88ab76c9f3fbed5ba8，与板级清单和已取输入完全相同。base45 在单模块构建期间额外将 AOSP 指纹示例标为不单独安装，Ninja 已进入实际编译。
- 两项安装声明由带哈希校验的临时补丁控制，构建退出反向应用并核对原值。此树仅用于 SystemUI 比较。**禁止带这两项临时设置生成整包或 vendor。** 厂商端两个重名目标的长期打包方案没有在此处理。
- base42 高内存阶段仅在救援 WSL 的专用构建目录短时建立 12 GiB 文件交换区。结束后已 swapoff 这个文件并删除，复核原 32 GiB 交换分区单独存在，oom_kill 计数 0。未改 fstab、WSL 默认设置或实体分区。

## 设备边界

此前仅核验本机 SystemUI 的只读 APK，记录签名、公有资源 ID、权限、共享 UID、持久标记和 DEX。常规安装也不能视为持久系统包的可回滚更新入口。本次只构建、对照、审计，不安装。镜像投屏需要真实外接设备与机主操作，普通桌面或虚拟显示均不能验收。
