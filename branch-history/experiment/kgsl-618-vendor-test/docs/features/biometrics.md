# 指纹、QSEECom 和 Gatekeeper

- 控制器：Goodix 指纹、QSEECom、Qualcomm SCM、SG/RPMB。
- 来源：`docs/PORTING/71-2026-12-07-GOODIX-FINGERPRINT-AND-QSEECOM-GATEKEEPER.md`、`patches/kernel/0014-qcom-scm-export-qseecom-compat-helpers.patch`、`patches/ack-61865/` 中 biometrics 相关内容以及 `evidence/2026-12-07-goodix/`。
- 依赖：TEE/Gatekeeper HAL、RPMB、厂商指纹固件和 SELinux policy。`recovery_a` 不能被用于替代正常启动链路。
- 实机：冷启动枚举、注册、触摸、RPMB 恢复和 qsee readiness。
- 跨 ROM：QSEECom ABI 和 Gatekeeper 服务需要目标 ROM 的 VINTF/SELinux 适配，不能把 LOS service 名称硬编码到通用层。
- 状态：内核和历史用户空间证据 `PARTIAL`。
