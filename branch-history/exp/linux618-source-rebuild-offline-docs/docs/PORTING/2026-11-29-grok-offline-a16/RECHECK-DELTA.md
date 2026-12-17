> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# 复核相对第一轮的变更

时间：2026-11-29，Asia/Shanghai。只更新本目录已有报告，并新增本文件。没有改 REPO / OUT / git。

## 第一轮过浅或有误的地方

- `WIRELESS-HANDOFF.md`：几乎只复述文档 28 和触控 host 日志，没有引用 QCA6390 DT、`pcie-wlan` / `m2-modules` Kconfig、可选 BT UART 变体、Hastings 固件名，也没有核对 072 上 `wpa_supplicant` 实际是 `disabled`。把「蓝牙证据不足」写得太笼统。
- `AUDIO-HANDOFF.md`：停在两份指定构建文件，断言「指定输入没有四扬声器证据」。漏了 `03-HARDWARE-INVENTORY.md`、`05-DRIVER-PORTING-MATRIX.md`、`13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md` 中明确的 4×TFA9894 / I2C `0x34`–`0x37` / TDM 记录，也漏了 `tfa98xx_QS.cnt` 与构建脚本容器哈希一致。过窄的检索导致结论听起来像「什么都没有」，其实是「有参考路径、没有 6.18 真机证据」。
- `VENUS-HANDOFF.md`：只用补丁文件名搜 `venus`，宣称 DT 路径「未找到」。没有搜 `firmware-name` 内容（实际只有 Adreno/触控），没有读上游 `sm8250.dtsi` 里 `status = "disabled"` 的 Venus 节点，没有对比驱动默认 `qcom/vpu-1.0/venus.mbn` 与库存 `qcom/sm8250/venus.mdt`，也没有提到 072 上已在跑的 `vendor.qti.media.c2`。
- `ACK-SELINUX-INDEX.md`：只抄文档 34 的提交锚点，没有把 `patches/` 逐项对照到公开 ACK 提交/路径；SELinux 只看了 072/073 两份图形日志。
- `BOOT-BLOCKERS.md` / `TOUCH-HANDOFF.md`：复核后没有发现需要改写的实质性错误或越界断言，故未重写。

## 各文件改了什么

- `WIRELESS-HANDOFF.md`：按 Wi-Fi / 蓝牙分节，补上 DT、Kconfig、清单哈希、072 HIDL init/VINTF 与 `getprop`（含 `wpa_supplicant` 未启动、`soc=hastings`）。区分真机已证与仅存在于树中的部分。
- `AUDIO-HANDOFF.md`：补上参考 DTS 四地址与 QS 容器哈希；明确 6.18 `patches/` 无 TFA DT、OUT 无放音日志；重写验证顺序。
- `VENUS-HANDOFF.md`：写明 073 未暴露 V4L2；上游节点默认 disabled；固件路径不一致；QTI C2 ≠ v4l2_codec2；给出不刷写前提下的下一步。
- `ACK-SELINUX-INDEX.md`：增加补丁对照表（USB `957b40b3b769`、DMA-BUF heaps / `4f27a6bc48bc`）；SELinux 补上 test-025/032/045/049 摘录中的 `avc:` 及发生条件。
- 新增本 `RECHECK-DELTA.md`。

## 仍受证据限制的部分

- Android Wi-Fi 关联/DHCP/稳定性：扩大检索后仍无成功日志。
- 蓝牙：没有 `hci0` 或扫描日志；Hastings 固件名与属性相符，但未证明已加载。
- 四扬声器：没有 6.18 DT，也没有 speaker-test 记录；未打开 QS/YC 容器，故 OEM 增益表未确认。
- Venus：未打开 `venus.mdt` 内容，不能证明它等同于驱动默认的 `venus.mbn`；073 也没有 `/dev/video*`。
- ACK：未拉取完整 `kernel/common` worktree，UFS/firmware-fallback 等小补丁没有对到单一 Change-Id。
- 072/073 仍无 `avc:`；更早诊断摘录里的拒绝全部是 Permissive。
