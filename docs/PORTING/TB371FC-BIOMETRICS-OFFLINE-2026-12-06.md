# TB371FC：人脸与指纹离线核对（12-06）

**未修好，不启用功能声明。** 本轮未连接平板或读写模板、PIN、persist、系统或安全分区。

- **Grok + 原厂证据：** hardware-misc/EVIDENCE.md 和 PATCHSET/02 与本仓库原厂 DTBO 2/7 结果相符：GPIO23 IRQ、GPIO85 reset、原厂符号 pm8150a_l11；是 Goodix 指纹平台节点，不是触屏。两份外部引用已离线解析。符号名不证明 6.18 的物理供电映射或电压；不能照搬 phandle。
- **DS 的适用范围：** Test-081-A-DECISION 第 49 行的 unavailable-feature 是旧诊断临时抑制 HAL 重试，不是修复。DS 另一份 ColorOS R5 / 原厂 4.19 记录曾正常录入和验证，只是设置入口异常。两条路线不能混判。797f6b9 的对照仅排除了旧重启由指纹服务重试触发的猜测。
- **当前指纹断点：** 09:43 相机复现包的独立 DTB（c28af441…）无指纹节点，不代表最终开机已应用全部 overlay 的树。新内核无 Goodix 指纹驱动配置。已提取的本方 vendor 树有 Fingerprint HIDL 2.1、vendor.fps_hal、fingerprint.default.so 和 Goodix 库；ELF 依赖与字符串指向 /dev/goodix_fp、libQSEEComAPI.so → 旧 /dev/qseecom。软件 KeyMint 路线移除了旧 QSEECom/Keymaster/Gatekeeper 声明；内核 CONFIG_QCOM_QSEECOM=y 是内核客户端框架，不等于旧版用户态 ABI 或可信认证令牌互通。旧驱动有本地改动和待审的资源与 Netlink 处理，未加载、未启用。需要配套板级驱动与可信认证链，不能只让设置页出现，也不能复制原厂世界可写节点权限。
- **当前人脸断点：** 已提取的本方 vendor 没有 Face VINTF 或启动服务，Grok/DS 当前交接也没有对应实现。不能由此断言原厂完整 system/product 没有人脸解锁；前摄能出图不等于可信认证、防误解锁或可供应用安全调用。不额外声明认证等级，保留原凭据入口。

## 准备好的检查

offline_audit.py 对两份原厂 DTBO DTS、09:43 候选 DTB、已提取 vendor、最新内核配置运行成功。报告包含依赖和 SHA，不含任何模板。接线后首轮仅运行 tools/biometrics/live_readonly.sh （Bash：adb -s SERIAL shell sh -s < tools/biometrics/live_readonly.sh），检查板型、设备节点、init 和 HAL 注册，不打开相机、不读模板、不改设置。后续真正验收时，指纹需能录入、锁屏解锁、拒绝错误手指，重启后仍按规则先输原凭据；人脸需真实录入、正常锁屏解锁及拒绝错误面孔。

参考：[Fingerprint HIDL](https://source.android.com/docs/security/features/authentication/fingerprint-hal)、[Face HIDL](https://source.android.com/docs/security/features/biometric/face-authentication)、[Android Authentication](https://source.android.com/docs/security/features/authentication?hl=en)。
