> **仅供参考：** 这些只是离线资料，由 Grok 整理/执行，仅供参考。不代表真机验收结论，也不是 Codex 的执行结果，不能当作已在平板上核实的结论。

# 音频交接（复核）· 四扬声器路径只确认有证据的部分

第一轮只读了 `configs/tb371fc-linux618-audio.config` 和 `scripts/build-tb371fc-linux618-audio.sh`，漏掉了硬件清单、移植矩阵、开源 HAL 规划、固件清单哈希，以及 072 vendor 音频服务状态。本轮补查后，**四扬声器在文档与参考 DTS 中有明确描述，但本仓库的 6.18 板级补丁和 OUT 日志里仍然没有真机发声证据。**

## 树内已有、但属于参考/规划级的「四扬声器」描述

这些是同型号 4.19 / 6.12 的代码与 DTS 记录，不是 6.18 已上机的 speaker-test。

- `docs/PORTING/03-HARDWARE-INVENTORY.md` 第 14 行：音频输出为 **4×TFA9894、ADSP、Q6AFE/Q6Routing、TDM**，等级 `CODE_PRESENT`；备注写明「4.19 codec、6.12 TFA98xx 补丁可审查。**DSP、保护和通道映射待核查**」。
- `docs/PORTING/05-DRIVER-PORTING-MATRIX.md` 第 11 行：P0 TFA9894；6.12 同型号 DTS 记录 **primary TDM 和四个 I2C 地址 `0x34` 至 `0x37`**。离线比对任务是核实 DSP/TDM 链路、四路映射、**QS/YC 固件和声学保护**。参考提交为 `d157b92721fbeeab823f56a677b3593babf3afe6`（同文件第 15 行，TB371FC-6.12）。
- `docs/PORTING/13-ANDROID16-MAINLINE-OPEN-HAL-PLAN.md` 第 19、31、60、91 行：规划路径为 QDSP6 + 4×TFA9894（primary TDM，I2C `0x34–0x37`）+ `tfa98xx_QS.cnt`；并写明必须先在 Linux 下 `speaker-test` 四路全响，再接 Android Audio AIDL。这是计划，不是验收记录。

本仓库 `patches/` 下所有 `.patch` 用 `TFA98`、`SND_SOC`、`speaker`、`0x34` 等检索，**没有 6.18 的 TFA / SoundWire / TDM 板级 DT**。也就是说，6.18 这边还没有把上述四个地址写进当前用于 072/073 的设备树补丁。

## 构建脚本、保护、OEM 容器（有哈希，未打开载荷）

- `configs/tb371fc-linux618-audio.config` 打开 `CONFIG_SND_SOC_SM8250=m`、`CONFIG_SND_SOC_TFA98XX=m`、`CONFIG_QCOM_APR=m`、`CONFIG_SOUNDWIRE=m`。
- `scripts/build-tb371fc-linux618-audio.sh`：在 `fd7cfd39c88596fec816639ad83cbf3e9d316372` 上合入板级 TFA98xx 补丁，跑 `tfa98xx-mtp-guard.py`，并要求 `tfa_dsp.c` 含 `KEY2 unlock blocked`、`set_mtp(0x%x, 0x%x) blocked`、`mtp_set(%d, %d) blocked`（第 49–51 行）。这是 **构建期 MTP 写入保护**，不是已测的增益曲线。
- 脚本校验的容器 SHA-256 `a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81`（第 28–29 行）与 `private-blobs/SHA256SUMS.txt` 第 140 行 `firmware/tfa98xx_QS.cnt` **完全相同**。另有 `firmware/tfa98xx_YC.cnt`（第 141 行）。这两份是 OEM 调音/保护容器的库存文件；本轮按约束未打开内容，因此 **不能把容器内部增益表写成已确认**。
- 脚本结尾是 `BUILD_ONLY`，只保证产出 `snd-soc-tfa98xx.ko`（别名含 `nxp,tfa9894`）和 `snd-soc-sm8250.ko`。

## 072 / 073 真机与 OUT 日志

- 072 `graphics-targeted.txt` 第 59–62 行：`vendor.audio-hal-aidl` 等 not found。`getprop.txt` 第 195 行 `init.svc.vendor.audio-hal=restarting`。072 vendor `etc/init/android.hardware.audio.service.rc` 存在，且 `onrestart restart audioserver`——这是旧 HIDL `android.hardware.audio.service` 在转，不是已验证的 TinyALSA / 四声道路由。
- 073 `modules.sha256` 只有 sdhci-msm、ktz8866、nt36523 面板，**不含** 音频模块。
- 在 `outputs/tb371fc-linux618-android16` 与 `evidence/` 下按文件名检索 `*audio*` / `*tfa*`，没有放音或 `speaker-test` 产物。

## 第二轮实际检索过的位置

`configs/tb371fc-linux618-audio.config`、`tb371fc-linux618-m2-modules.config`、`tb371fc-linux618-android16-mainline.config`；`scripts/build-tb371fc-linux618-audio.sh`；`docs/PORTING/01`、`03`、`05`、`13`；`patches/*.patch`（无 TFA DT 命中）；`private-blobs/SHA256SUMS.txt` 与 `firmware/tfa98xx_QS.cnt`、`tfa98xx_YC.cnt` 的文件名；072 vendor `android.hardware.audio.service.rc`、`getprop.txt`、`graphics-targeted.txt`；073 `modules.sha256`；OUT/evidence 下按 audio/tfa 文件名检索。

## 建议 Codex 的验证顺序（仍未执行）

1. 先把 6.12 参考 DTS 中 `0x34`–`0x37` 与 primary TDM 对照进 6.18 板级 DT，确认节点存在后再装 `snd-soc-tfa98xx` / `snd-soc-sm8250`。
2. 投放 `tfa98xx_QS.cnt`（哈希已与脚本锁定），保持 MTP 保护，不解锁 KEY2。
3. Linux 下看 `/proc/asound/cards` 与 widget，再 `speaker-test` 四路。这一步通过之前，不要宣称四扬声器已就绪。
4. 最后才接 Android Audio HAL。072 现有 `vendor.audio-hal` 在重启，不能当验收基线。

**本报告结论：不要在下一轮按「四扬声器已在 6.18 上就绪」做 Android 音频集成。树里能确认的是 4×TFA9894 的参考地址/TDM 记录、QS 容器哈希与 MTP 写入保护；缺 6.18 DT、缺模块打包、缺真机四路放音。**
