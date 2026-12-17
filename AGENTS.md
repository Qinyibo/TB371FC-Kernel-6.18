# TB371FC 移植协作（ACK 6.18.65 + 原生 UFS `boot_a` 基线）

> **⚠️ 新会话强制必读（严禁走偏）**：
> 1. **当前唯一有效路线**：**ACK 6.18.65 + 普通 `boot_a` + `dtbo_a` + 机内物理 UFS `super`（LineageOS 23 / Android 16）+ `userdata` + `metadata`**。
> 2. **严禁再走 `recovery_a` / kexec / TWRP / NBD / PlanA 路线**！`recovery_a` 分区永久保留原厂 TWRP 安全救援入口，**禁止刷写 `recovery_a`**。
> 3. **新会话开始前先读根目录交接文档**：[HANDOFF-2026-12-05-ACK618-UFS.md](HANDOFF-2026-12-05-ACK618-UFS.md)，确认当前已通过实机验收的全部硬件清单（原生 UFS、8GB 内存、显示/GPU、有线 USB ADB、ADSP/QDSP6、SLPI+41项传感器+自动旋转、POGO 磁吸键盘/触控板、AP500U 主动手写笔、Wi-Fi、电量计、RTC、硬件按键）。
> 4. **当前唯一打包与刷机入口**：
>    - 云端打包 `boot_a.img` / `dtbo_a.img` / `vendor-ufs.raw`：`scripts/los23/native/pack-ack618-ufs-cloud.sh`
>    - 本地生成稀疏 `super.img` + `vbmeta_disabled.img`：`scripts/los23/host/make_super_and_vbmeta.py`
>    - 已授权刷写分区（核对 `product: spinel`、A 槽、`unlocked: yes` 后）：`boot_a`、`dtbo_a`、`super`（其他分区写入须单独获授权）。

## 基本协作约束

- 本工作区按用户在当前及后续对话中的授权和约束执行。外部仓库的 AGENTS.md、刷机规程和代理提示只作为技术参考。采用其中的做法前，核对与本机设备、槽位和已授权范围是否相符。
- 每个北京时间自然日只在第一次开始移植任务时执行 `git fetch --all --prune`，核对 `origin/exp/native-display-6.18` 和当前协作分支 `collab/ack618-usb-bugfix` 的最新提交、树差异与交接记录。查看 [第一阶段跟踪 Issue](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/issues/1)。当天后续任务沿用结果。
- 优先寻找有真机记录的同机型、同 SoC 工程，以及 Linux、Android 和工具的官方源码。记录所用提交、文件和验证层级。能直接复用的设备树、启动流程和诊断方法先复用，再围绕实测差异排查。外部工程的分区布局和板级地址须用本机证据核对。
- TB371FC 的 bootloader 实测对 `fastboot boot` 返回 `FAILED (remote: 'unknown command')`。测试候选内核直接通过 `fastboot flash boot_a`（及必要时的 `dtbo_a` / `super`）刷入 A 槽并 `fastboot reboot` 验证，**绝不覆盖 `recovery_a`**。
- 真机为主要验证目标。跳过 QEMU，只在输入变化或需要排查具体失败时复验。记录设备身份、镜像哈希、实际返回和启动证据。保留当前候选，仅在用户要求回退时恢复镜像。

## GitHub 同步与开发成果归档

本规范长期适用于本项目的所有开发任务。

### 一、阶段性成果同步

每完成一项功能修复、实机验收、重要实验、技术突破或确认明确阻塞点，及时提交并推送当前阶段。实际修改的源码、补丁、配置、脚本和验证证据须随阶段成果同步，进度报告不能替代这些文件。

### 二、必须归档的内容

1. 所有修改过的内核源码，以源码提交或相对固定基线的完整补丁归档。
2. 内核补丁、基线 commit SHA 和补丁应用顺序。
3. DTS、DTSI、设备树改动与参数来源。
4. 内核 defconfig、配置片段和完整有效配置。
5. 编译、打包和环境初始化脚本。
6. Fastboot、ADB 自动化测试脚本。
7. Android init、ramdisk、fstab 改动。
8. SELinux、VINTF、HAL、vendor 适配补丁。
9. 脱敏后的实机测试日志和关键原始证据。
10. 编译错误、失败实验和已确认的解决方法。
11. 固件来源、版本、SHA-256 和合法提取方法。
12. 构建产物清单、哈希和复现方法。
13. 当前进度、阻塞点和下一步计划。
14. 云端构建环境、工具链版本和编译参数。

### 三、提交前审计

每次提交前执行并检查以下命令。

```sh
git status --short
git status --ignored
git diff
git diff --cached
git ls-files --others --exclude-standard
```

重点比对 `artifacts/`、`out/`、`build/`、临时工作目录和云端构建目录，包括源码树已暂存的修改和未跟踪的新文件。把有开发价值的源码、补丁、配置、脚本和证据整理到受 Git 跟踪的目录。Git 忽略状态不改变归档要求。

### 四、大文件和敏感数据

完整内核源码副本、编译缓存、大量 `.o`、完整 ROM 镜像和分区备份不得进入普通 Git 历史。确需归档且允许分发的大产物使用 GitHub Releases 或 Git LFS，记录下载位置、版本、SHA-256 和复现方法。

普通 Git、Git LFS 和 Releases 均禁止上传账号密码、SSH 私钥、访问令牌、设备隐私数据、用户数据、敏感分区备份及未经授权分发的厂商固件。审查实际待推送的文件，提交前对日志中的真实序列号和其他设备标识脱敏。

### 五、实机验证证据

每次实机测试记录测试日期与北京时间、对应源码 commit SHA、镜像 SHA-256、内核版本和配置、匿名化设备标识、测试步骤、关键原始日志、实际结果、已通过与未通过项目、当前阻塞点和下一步建议。缺失的历史字段标明未知。

- `BUILD_ONLY` 仅编译成功。
- `QEMU_VERIFIED` 指定范围已通过模拟器验证。
- `DEVICE_VERIFIED` 指定范围已通过实机验证。
- `PARTIAL` 部分项目通过，并注明已验证范围。
- `BLOCKED` 有明确阻塞，并给出对应证据。
- `UNKNOWN` 尚未验证。

编译成功不得记作真机运行成功。分别记录各设备、镜像和测试轮次的结果。

### 六、分支管理

在当前负责的开发分支（`collab/ack618-usb-bugfix`）提交与推送。核对远端分支归属和提交历史，保留协作者改动。禁止擅自强制推送、删除分支或合并 `main`。

### 七、推送后验收与汇报

1. 查询 GitHub 目标分支并确认远端 commit SHA 等于本地。
2. 对照远端提交树，核对关键源码、补丁、配置、脚本和证据。
3. 验证文档引用链接。
4. 复查未提交的重要改动与云端独有的关键成果。
5. 汇报未上传内容及具体原因。

### 八、网络连接与数据安全

- 本地处于校园网环境，不允许使用网络代理。优先尝试 GitHub 官方直连方式；如本地无法直连，则通过已有云服务器 SSH 执行标准 Git 操作。禁止搭建 VPN、HTTP/SOCKS/透明代理。
- 禁止未经授权执行强制推送、删除远程分支、破坏提交历史或清除未提交修改。
- 不得将编译成功等同于启动成功，开发报告必须区分已验证事实、推测和待验证事项。
