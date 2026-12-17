# TB371FC Kernel 6.18 — Linux 6.18 / ACK 6.18.65 + Android 16 / Android 17

Lenovo TB371FC（小新 Pad Pro 12.7 / Qualcomm SM8250 / spinel）的 Linux 6.18 & Android Common Kernel 6.18.65 移植工程公开资料。

## 分支

| 分支 | 内容 |
| --- | --- |
| `linux-6.18` | Linux 6.18 纯内核硬件 bring-up（原生显示、触控、Adreno 650、PCIe/WLAN、UFS 等） |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 原生 UFS 启动与硬件适配 |
| `android-17` | AOSP 17 QPR2 + ACK 6.18.65 当前开发线（QMP01 / PNO01 / MEDIA32 等） |
| `main` | 仓库导航、已知问题与公共说明 |

每个分支根目录下都有该阶段的 `README.md`、`docs/`、`patches/`、`configs/`、`scripts/` 与 `evidence/`。原始证据中的设备序列号、主机路径、局域网地址、邮箱等已统一替换为占位符。

## 当前验证基线（Android 17 线）

- `boot_a` / QMP01：31,657,984 B，SHA256 `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01：110,534,656 B，SHA256 `a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32：1,330,266,112 B，SHA256 `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- 验证点：`sys.boot_completed=1`、`ro.zygote=zygote64`、64 位 `mediaserver64` 静默 H.264 解码通过、USB ADB 与无线 ADB 同启动、`/data` F2FS `CP: Good`（正常启动时）

## 已知问题

完整列表见 [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md)。目前仍处于开发阶段，**不适合作为日常主力机系统**。

## 不包含/已剥离内容

为遵守第三方权利人许可与隐私保护，本公开仓**不包含**：
- 原厂闭源固件（`private-blobs/firmware` 等）、设备分区镜像与签名镜像
- 系统和厂商二进制（`.img/.raw/.ko/.so/.apk` 等预编译产物、设备截图/录像）
- 私有测试记录中的真实设备序列号、个人路径、局域网地址等（文本中已脱敏为占位符）

每个分支根目录的 `EXCLUDED-BINARY-ASSETS.csv` 记录了被排除二进制的路径、字节数和 SHA256；原厂固件请从你合法持有的设备/官方渠道获取。

## 相关仓库

- Android 17 归档文档与证据：[TB371FC-A17-ACK-Archive](https://github.com/Qinyibo/TB371FC-A17-ACK-Archive)

## 许可与声明

- Linux 内核及内核补丁按 GPL-2.0 许可（见 `COPYING`）；其他文档与脚本仅用于本项目说明与复现，第三方内容归各自权利人所有。
- 本项目与 Lenovo、Qualcomm、Google 无关联；刷机有变砖与数据丢失风险，后果自负。
