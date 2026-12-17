# 243 · Android 机内 UFS 载荷的实际加密策略

在同机 <DEVICE-SERIAL> A 槽，以已经校验的 236 镜像 `D:/capture/test-236-gzip-loader-control/test-236.img` 从 `recovery_a` 启动。镜像 SHA-256 `320f5e46b0f304b4b4b71d3587bbdfdb66dec9243d5bde91e240c4c832379cbf`，本轮不更改启动镜像、机内 UFS 的 Android 镜像或 fstab。系统和 vendor 读取机内 UFS，原有测试 overlay 与 PDB RAM fixture 继续使用。新探针只读取当前诊断内核的 fscrypt policy，不导出密钥及密钥标识。探针 ELF64 AArch64 静态编译，`-Wall -Wextra -Werror` 通过，SHA-256 `de91b610a61292572afe5aed77546a45c89ca99e02fc56b6184f04fa9867cc74`。

认证 ADB 读到同一启动的 SDK 36、A 槽以及 uptime 51.05 秒时 `sys.boot_completed=1`。验证 97 个实体块节点为只读，再将探针送到 RAM 中的 `/dev`。`/metadata` 为 ext4 loop7，`/data` 为 F2FS dm-49，后者的下游设备为 loop6，目标为 `default-key`。两份 loop backing file 都来自诊断 initramfs 的临时卷。系统属性 `ro.crypto.type=file`、`ro.crypto.state=encrypted`、`sys.user.0.ce_available=true`。

`FS_IOC_GET_ENCRYPTION_POLICY_EX` 实际读到 `/data/system_de/0` 和 `/data/system_ce/0` 都使用 fscrypt v2，内容算法 AES-256-XTS（1），文件名算法 AES-256-CTS（4），flags 0x2。两个目录的 v2 key identifier 不同，探针只输出比较结果。该结果覆盖同一个 Android 启动里的元数据加密与 DE/CE 策略。不覆盖实际 UFS userdata 上的持久化、下一次重新建立密钥或 PIN 解锁。[AOSP FBE 格式](https://source.android.com/docs/security/features/encryption/file-based) · [AOSP 元数据加密](https://source.android.com/docs/security/features/encryption/metadata)

首个主机 CDC 观察器遇到非 UTF-8 序列，在 GBK 控制台输出时退出。保留已收到的原始字节，另开日志目录在同一次设备运行中恢复 CDC 与 ADB 采集，未重新刷候选或重启。FBE 证明见 `D:/capture/test-243-fbe-live-qualification/resumed/adb-live.jsonl` 的 `fbe-live-proof`。之后认证 ADB 请求回到同机 Fastboot，恢复原 TWRP 并回读验证 `recovery_a`，再次确认两启动分区摘要与测试前一致。试验只刷写已授权的 `recovery_a`。
