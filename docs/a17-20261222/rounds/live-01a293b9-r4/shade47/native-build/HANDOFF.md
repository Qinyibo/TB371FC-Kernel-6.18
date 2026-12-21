# #47 投屏后通知栏下拉失效 · 2026-12-21 02:43（UTC+8）

交接时原操作者 Codex-01a293b9-r4。以当前 NEXT、进程和实际文件为准。此页仅供接续 #47 同源构建，不等于允许安装或刷机。

## 最后完成的动作

- 机主把自然触发条件收窄到镜像投屏之后。已有故障手势到达 SceneContainer，连续未见 gone → shade，系统主动展开再收起曾暂时恢复。未证明弹窗遮住输入，未证明一定有旧收集器覆盖，也不能直接归因于重复 DOWN。请在投屏前、提示、镜像中、退出后对齐同次启动与显示器。避免投出私人通知。
- 上级目录 SystemUI-47-DEX.md、README.md、verified.txt 和两个候选补丁为必要证据。diagnostics-only.patch 与 0001-SystemUI-scope-shade-actions.patch 各自从干净基线开始，不能叠加。当前 SystemUI 源码未打这两个补丁，没有编译成功的 APK，也未更新设备。先补启动、写入、读取、退出的所有者和合法过滤状态证据。
- 原机 SystemUI 位于 system_ext/priv-app/SystemUI/SystemUI.apk，PERSISTENT，共享 android.uid.systemui。已采文件 SHA-256 8386c603f1404182af1b4259b24433d3c550e548fa97dba77d0d0093e1abc29e，v3 签名证书 SHA-256 c8a2e9bccf597c2fb6dc66bee293fc13f2fc47ec77bc6b2b0d52c11f51192ab8。仅凭证书不能断言同一构建或能正常替换。先核完整版本、资源、类路径、权限、签名和 PackageManager 对持久系统包的更新与回退限制。禁止绕过校验。system_a 只读。
- 原救援 WSL 内 prepare3.exit 为 rc=0，prepare3.log 最后 TOTAL 463 staged。这是检出项目数。已核构建图空闲、持锁进程主动 RELEASE_47 后退出 0。旧 PID、旧会话号和所有者不能复用。没有启动新的编译或设备作业。
- 02:42 Windows 仍有 fetch47.py 的 toolslinux、frameworks、external-core、toolset2 四批公开 AOSP 源码下载，meta 有 567 个 JSON，当时有 8 个 .partial。该数会变。只写此目录 packs、meta、logs，不操作 WSL 或设备。检查 Get-CimInstance Win32_Process 的 python.exe、git.exe、wsl.exe 命令行和各 *.list、logs/*.txt、meta/*.json 的交集。不要重复下载、不要碰活跃 .partial。结束后按 commit 验收，失败项对照 retry01 日志与元数据去重。遇 429 降并发退避。下载中断先核所有者与目录完整性，再仅重试缺项，另用新标签，保留原始日志。

## 可复现的构建位置

Windows 工作目录为此文件所在目录。原台式机的 TB371FC-Rescue-1219 中 U=/var/tmp/role47-01a293b9，L=$U/ubuntu，隔离 Ubuntu 内源码 /work，检出凭据为 <WSL_USER_HOME>/a17/stamps。没有理由直接访问虚拟磁盘。先按 NEXT 独占，再核无人占用，用 flock -n 分别持有 $U/.build-lock 和 $U/graph.lock 覆盖整个作业。不要复用旧 PID 检查。用私有 mount namespace，临时 proc 和只读绑定本目录至 /input，chroot 内 uid/gid 1000 的 ui47 无额外权限运行。检查 checkout.py 后，按需执行 python3 -B /input/checkout.py，只消费已完成并核实的 Git 包与元数据。禁止删除现有 out 或把外部工程内容批量覆盖进来。

- 公开 manifest-a17.xml，frameworks/base commit 008444ab4b0b846a884dcbe6de97d8d5cd4e7451，SceneContainer.kt 的 SHA-256 9cf5c0e34fc58254a28756f1dc662edcd89369bfdf78dc5597c33c879fb00e27。其他组件逐项记录实际 commit，不能只凭分支名认同源。
- 设备目录 device/lenovo/tb371fc 和已核 15 个模块在隔离树内，见 vendor-verified.sha256。目标是 tb371fc-trunk_staging-userdebug，BUILD_ID CP4A.261205.010，SDK 37 DEV preview 1，须以实测 dumpvars 验证。最近一次 vars3.log 报 toolchain/pgo-profiles/sampling/afdo_profiles.mk 缺失，检出新项目后重查。不伪造 mk，不跳过依赖，不绕过安全限制。增量 Ninja -j4，单图单作业。

隔离环境内的配置复查命令如下。仅在以上前置条件成立后使用。

~~~sh
cd /work
export TARGET_PRODUCT=tb371fc TARGET_RELEASE=trunk_staging TARGET_BUILD_VARIANT=userdebug
export OUT_DIR=out BUILD_NUMBER=eng LC_ALL=C.UTF-8 LANG=C.UTF-8 TMPDIR=/tmp
export GOMAXPROCS=4
export BUILD_DATETIME=1796885727
build/soong/soong_ui.bash --dumpvars-mode --vars="TARGET_PRODUCT TARGET_DEVICE TARGET_BUILD_VARIANT TARGET_RELEASE PLATFORM_VERSION PLATFORM_VERSION_CODENAME PLATFORM_SDK_VERSION BUILD_ID TARGET_ARCH TARGET_2ND_ARCH PRODUCT_CHARACTERISTICS PRODUCT_AAPT_CONFIG PRODUCT_AAPT_PREF_CONFIG SYSTEM_EXT_PARTITION_NAME"
~~~

## 交付前条件

候选应由实际控制该问题的 AOSP 组件修复。合法空动作应能就绪，旧收集器不得覆盖新所有者，退出后不能残留可用旧动作。还要检验策略禁用、锁屏、横竖屏、多指、多显示器、重入及退出。仅完成主机模拟时保留待实机状态。机主若不在场且缺实体投屏条件，先推进其他独立工作。
