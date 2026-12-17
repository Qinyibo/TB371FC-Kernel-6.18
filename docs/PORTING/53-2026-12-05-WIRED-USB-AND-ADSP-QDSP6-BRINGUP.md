# 53 · 有线 USB ADB 冷启动自动上线 + ADSP PAS / QRTR / PDR / QDSP6 APR 全栈实机验收

- **日期**：2026-12-05 18:17–18:19 CST（UTC+8）
- **设备**：`device01`（Lenovo TB371FC / SM8250，A 槽，`product: spinel`，`unlocked: yes`，`recovery_a` 保留原厂 TWRP 安全救援入口）
- **内核**：`6.18.65-tb371fc-android16-firststage+ #7 SMP PREEMPT Sat Dec 5 11:07:46 CST 2026 aarch64`
- **基线提交**：`05376fb95196288ec7557e93c423123e167fc770`（`collab/ack618-usb-bugfix`）
- **打包脚本**：[pack-ack618-ufs-cloud.sh](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/scripts/los23/native/pack-ack618-ufs-cloud.sh)
- **脱敏原始证据**：[2026-12-05-wired-usb-adsp-q6.txt](file:///Users/<HOSTUSER>/Documents/ChatGPT/6.18%20内核移植/evidence/android/2026-12-05-wired-usb-adsp-q6.txt)

---

## 一、本轮验证结论汇总

| 验证项目 | 验证等级 | 关键实机证据 |
| --- | --- | --- |
| 原生有线 USB ADB 冷启动自动上线 | `DEVICE_VERIFIED` | 重启后 `t+22s` 宿主机自动枚举 `18d1:4ee7` (`TB371FC`)，`sys.usb.controller=a600000.usb`、`sys.usb.state=adb`，`adb push` 实测 `78.3 MB/s` |
| ADSP PAS 远端处理器冷启动 | `DEVICE_VERIFIED` | `remoteproc0` (`name=adsp`, `firmware=qcom/sm8250/adsp.mdt`) 在 `3.110s -> 3.238s`（`0.128s`）完成 PAS 验签启动并进入 `state=running` |
| ADSP GLINK-Edge / RPMSG 建链 | `DEVICE_VERIFIED` | `apr_audio_svc`（绑定 `qcom,apr`）、`IPCRTR`、`fastrpcglink-apps-dsp`、`LOOPBACK_CTL_LPASS` 等 7 个通道全部上线 |
| ADSP QRTR + PDR (`pd-mapper`) + QDSP6 APR 子服务 | `DEVICE_VERIFIED` | 启动 `/vendor/bin/pd-mapper`（提供 `adspr.jsn`/`adspua.jsn`，注册 QRTR Service 64）并加载 `qrtr-smd.ko` 后，Node 5（ADSP Service 66/43/24/769）上线，`/sys/bus/aprbus/devices/` 全部 4 个 QDSP6 服务（`q6core`、`q6afe` 含 `dais`/`clock-controller`、`q6asm`、`q6adm`）完成驱动绑定 |
| 4×TFA9894 扬声器与 SM8250 ALSA 声卡 | `UNKNOWN`（下一步） | 当前 `/proc/asound/cards` 尚无声卡，`i2c@884000` 尚未启用且待集成带 MTP 保护的 `snd-soc-tfa98xx.ko` 与板级 TDM `sound` 节点 |

---

## 二、技术根因与解决方案

### 1. 原生有线 USB ADB 冷启动自动上线
- **根因**：主线 ACK 6.18 的 DWC3 UDC 名称为 `a600000.usb`（而非 4.19 的 `a600000.dwc3`），且 `init.tb371fc.usb.rc` 需要设置 `idProduct=0x4ee7` 与 `sys.usb.controller=a600000.usb`。
- **修复**：在 `pack-ack618-ufs-cloud.sh` 中将 `cmdline` 的 `androidboot.usbcontroller` 与 `vendor/etc/init/init.tb371fc.usb.rc` 统一改为 `a600000.usb` + `0x4ee7`。刷入新版 `boot_a.img` 与 `super.img`（保留 `userdata`/`metadata`）后冷启动 `22s` 即自动上线有线 root ADB。

### 2. 彻底攻克 ADSP PAS 固件 `-2 (ENOENT)` 并打通 QDSP6 APR 全栈
- **根因 1（固件路径与 `SwitchRoot` 隔离）**：上游在晚期用户态加载 ADSP 固件会遇到 `init_task` 初始根隔离导致的 `-2 (ENOENT)`。通过在 `board-ufs.dtb` 启用 `/soc@0/remoteproc@17300000`（`status = "okay"`, `firmware-name = "qcom/sm8250/adsp.mdt"`，保留内存 `0x8a100000` 大小 `0x1d00000` 与原厂 `pil_adsp_region@8a100000` 完全一致），并将合法提取的原厂 `adsp.mdt` + `adsp.b00..b18`（总计 15 MiB）与 `qcom_q6v5_pas.ko` / `apr.ko` / `pdr_interface.ko` / `q6*` 打入 `boot_a` initramfs，在 `/init` 交接给 `/first_stage_init` **之前**完成 PAS 验签启动，`0.128s` 即进入 `running`。
- **根因 2（APR 子服务挂起）**：`q6core`/`q6afe`/`q6asm`/`q6adm` 依赖保护域 `msm/adsp/audio_pd` 上报 UP。需要同时满足两个条件：
  1. 加载 `net/qrtr/qrtr-smd.ko` 绑定 `glink-edge.IPCRTR`，使 ADSP Node 5 的 QRTR Service 66 (`SERVREG_NOTIF`) 可达；
  2. 运行 `/vendor/bin/pd-mapper` 并提供 `adspr.jsn` / `adspua.jsn`（`/vendor/firmware_mnt/image/`），注册 QRTR Service 64 (`SERVREG_LOC`)。
- 实机验证两者就绪后，`aprbus` 上 `aprsvc:service:4:{3,4,7,8}` 立即完成注册并分别绑定 `qcom-q6core`、`qcom-q6afe`、`qcom-q6asm`、`qcom-q6adm`。上述两项均已固化进 `pack-ack618-ufs-cloud.sh`（加入 `qrtr-smd.ko` 及 `init.tb371fc.adsp.rc`）。

---

## 三、镜像与复现清单

| 产物 | 大小 | SHA-256 | 说明 |
| --- | --- | --- | --- |
| `boot_a.img` | `58,056,704` B (55.37 MiB) | `c08a135e22b5ed76d67dc9b323d1f78ee8e776a9d080639fb121b61501e15866` | 含 ADSP PAS + QDSP6 模块 + 原厂 ADSP 固件 + 有线 USB 修正（<= 96 MiB 上限） |
| `vendor-ufs.raw` | `501,952,512` B (478.7 MiB) | `fef871f26615c391daa00d6604d3748cb4cf31a22c84ae8bef2df2f9d7b47a0b` | 含修正 `a600000.usb` + `0x4ee7` 的 `init.tb371fc.usb.rc` |
| `dtbo_a.img` | `4,299,963` B | `45fc5e3255adb44d9c3979bb6af9b87508da1508a9230585c38c976be45274c8` | 原厂 14 项 DTBO 表替换索引 2 |

> 注：厂商专有固件（`adsp.mdt`、`adsp.b00..b18`、`adspr.jsn`、`adspua.jsn`）与大体积镜像按 `AGENTS.md` 规范保留在本地/云端受控目录，不进入 Git 历史。

---

## 四、下一步计划

1. 移植带 MTP 写入保护（禁止 KEY2 解锁）的 `snd-soc-tfa98xx.ko` 到当前 ACK 6.18.65 内核树。
2. 在 `board-ufs.dtb` 启用 `i2c@884000` 下的 4 颗 TFA9894（`0x34`–`0x37`）、Primary TDM DAI 与 `sound` 声卡节点，加载 `snd-soc-sm8250.ko` 与 `tfa98xx_QS.cnt`。
3. 实机验证 `/proc/asound/cards` 出现 SM8250 声卡，并通过 `tinyplay` / Android `AudioFlinger` 验收四扬声器实际出声。
