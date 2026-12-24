<p align="center">
  <img src="./assets/readme/hero.en.svg" width="100%" alt="TB371FC Kernel 6.18 — Android 17 + Linux 6.18 bring-up base for Lenovo Xiaoxin Pad Pro 12.7: open HDR10+ stack, native JamesDSP audio, 24-patch color-calibrated open cameras, SELinux Enforcing, no glue layer">
</p>

<p align="center">
  <a href="README.md">简体中文</a> ·
  <a href="README.en.md"><b>English</b></a> ·
  <a href="README.ja.md">日本語</a> ·
  <a href="README.ko.md">한국어</a> ·
  <a href="README.ru.md">Русский</a>
  <br>
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest">Download latest release</a> ·
  <a href="https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md">Docs &amp; notes</a> ·
  <a href="KNOWN-ISSUES.md">Known issues</a> ·
  <a href="BRANCHES.md">Branches</a>
</p>

## What is this project?

**In short: an Android 17 + Linux 6.18 bring-up base that uses the open-source ecosystem to squeeze the real limits out of the Lenovo Xiaoxin Pad Pro 12.7 (2023) — not a polished daily-driver ROM, and not a "boots and lights up" demo, but a clean foundation that keeps pushing the hardware further.**

The official software for this tablet no longer receives new Android versions. The **mission** of this project is to lean on the open-source ecosystem as far as possible — Linux 6.18, AOSP, Mesa Turnip / freedreno, JamesDSP, `v4l2_codec2` and every driver source we can get publicly — to unlock what this screen, these four speakers, the Adreno 650 GPU and both cameras can really do: 144 Hz HDR10+, native AIDL audio effects, an open GPU and 64-bit media pipeline, and 24-patch color-calibrated open cameras. Every link is verified on the real device, fixes live inside the native component responsible for them, and every step leaves checkable evidence.

Three things we value most:

- **Full end-to-end bring-up (actually hitting the hardware limits)**: from screen, touch and sound to Wi‑Fi, keyboard, stylus, cover and camera, every link runs on the real device — the goal is to reach the real ceiling of the hardware and open stack, not to settle for "good enough".
- **Security really switched on (SELinux)**: pushing hardware harder shouldn't come from turning security off. Permissions are filled in one by one, and enforcing mode stays on through boot, restart, sleep and wake.
- **No glue holding it together**: every problem is fixed inside the native component responsible for it — no extra background daemons, wrapper layers or mystery black-box patches. Hardware capability should come from the native open stack, not from layers of glue.

> So if you are looking for a ready-to-use daily-driver custom ROM, that is not this project's current goal. If you want to keep digging into this hardware's open-source potential, or port, research and build on top of it, this gives you a clean starting point, reusable patches and verifiable evidence.

## Highlights: what we pulled off

- **Open-source HDR10+ end to end**: not just an HDR badge — from Venus V4L2 decode and SurfaceFlinger composition to HWC04/DPU output, HDR10 / HLG / HDR10+ metadata, 10-bit AB30, DSPP GC/Gamma and 8bpc dithering all run through the open stack; the panel reports `[2,3,4]` and 420.0 / 0.323 nits, Bilibili HDR plays in true color, with no closed Dolby / QTI HDR stack.
- **Native AIDL JamesDSP audio effects**: dedicated hookup for the 4× TFA9894 speakers, `Effect ID 19` (POST_PROC, Volume::NONE), idle convBench thread removed; playback standby avg 1.10 ms, max 4.44 ms, zero underruns — four-speaker effects run inside the native AIDL audio framework.
- **Modern open GPU stack**: Mesa 26.3.3 Turnip / freedreno replaces the closed Adreno userspace — Vulkan 1.3.363 (190 extensions), 60 EGL configs including 10-bit RGBA_1010102; after V22 disabled the full-screen launch blur, startup jank dropped from 1.78% to 0.33% / 0.56%.
- **Native 64-bit media + HEVC Main hardware encode**: 64-bit `mediaserver64` + AOSP `v4l2_codec2`; HEVC Main 16/16 and AVC 10/10 encode-decode round trips pass (max error 1); Venus V17/V18 fixes the fake 128×128 resolution caused by CSD/flush, and 4K HDR playback in Bilibili starts properly; no closed QTI OMX components.
- **Native PowerHAL V7 + ADPF scheduling**: in-house AIDL PowerHAL + `powerhint.json`, 6 modes, CPU/GPU ADPF session hints, thread-level uclamp, W11 GPU devfreq 20 ms / 45 / 12 — performance and power scheduling run through native components.
- **SELinux truly enforcing**: stays Enforcing through cold boot, second reboot, sleep and wake; `KDEVTMPFS_AVC=0`, zero new tombstones; the remaining 8 non-app denials wait for a minimal V26 policy patch — no temporary permissive fudge.
- **No glue + boot stability**: W10-FINAL fixes the startup black screen and DRAM throughput collapse, **60/60** ACK→ACK reboot rounds passed; W12 fixes POGO keyboard offline false reports and ghost cursor; V23 Hall cover passed 6 consecutive SLEEP/WAKE rounds; drivers and userspace are almost entirely open source — no background daemons, wrappers or black-box patches.
- **Open-source dual cameras + 24-patch color-chart calibration**: both cameras are fully open (AOSP 17 native dual-camera AIDL V4 Camera Provider + project source); S5K4H7 rear and HI1339 front both process RAW10 directly. A **24-color chart** (4 neutral patches rear / 6 neutral zones front) drives statistical fitting for white balance + 3×3 CCM + soft highlight roll-off + sRGB LUT; photos and video share one software ISP, with no closed QTI camera stack. Calibration scripts and statistics are public and reproducible.
- **Full accessory chain working**: touch + active stylus, magnetic keyboard/touchpad, Hall cover open/close, USB tethering / MTP / PTP, native dual-camera AIDL + flash, Wi‑Fi / Bluetooth and more.

## Hardware, drivers and open-source status

> **In short: almost the entire driver and system stack is open source.** Only a few vendor firmware images or binaries remain closed (Qualcomm ADSP/SLPI/GPU/Venus/Wi‑Fi/Bluetooth firmware, touch/audio tuning data, Goodix fingerprint libraries, etc.); they are kept only as required firmware / minimal blobs and never committed to the public Git tree.

| Hardware | Kernel driver | Userspace components | Open-source status |
| --- | --- | --- | --- |
| CPU / RAM / UFS storage | Linux 6.18 / ACK 6.18.65 scheduler, cpufreq, `ufs-qcom`, `sdhci-msm` | AOSP native | 🟢 Open (GPL-2.0 kernel) |
| GPU · Adreno 650 | `msm` / freedreno DRM driver, GPU devfreq (W11 tuning) | Mesa 26.3.3 Turnip / freedreno (Vulkan 1.3.363, GLES) | 🟢 Open; GPU microcode `a650_gmu.bin` / `a650_sqe.fw` / `a650_zap.*` are closed firmware |
| Display · 12.7" 2944×1840 144 Hz (Tianma/BOE) | `panel-novatek-nt36523` + msm DPU/DSI (AB30, 8bpc dither, DSPP GC/Gamma, HDR10+ patches) | `drm_hwcomposer`, `minigbm`, SurfaceFlinger / HWC3 | 🟢 Fully open stack |
| Touch + active stylus | `nt36523_ts.ko` (Novatek SPI), `tb371fc_gt9772.ko`, AP500U stylus protocol (`0x7B` enable) | Android native input | 🟢 Open; touch controller firmware `novatek_ts_*.bin` is closed firmware |
| Wi‑Fi + Bluetooth · QCA6390 | `ath11k` / `ath11k_pci`, `mac80211`, `hci_qca` / `btqca` / `hci_uart` | AOSP `wpa_supplicant`, Bluetooth AIDL HAL | 🟢 Open; Wi‑Fi/BT firmware (`amss.bin`, `board-2.bin`, `m3.bin`, `htbtfw20.tlv`, `htnv20.bin`) are closed firmware |
| Audio · 4× TFA9894 + WCD938x + LPASS | ASoC QDSP6 / APR, `snd-soc-tfa98xx.ko`, board audio patches | AOSP AIDL Audio HAL + JamesDSP native AIDL effects | 🟢 Open; tuning container `tfa98xx_QS.cnt` and ADSP firmware are closed firmware |
| Camera · rear S5K4H7 + front HI1339 | `qcom-camss`, `i2c-qcom-cci`, `s5k4h7.ko`, `hi1339_raw.ko` | AOSP 17 native dual-camera AIDL V4 provider (project source, RAW10 + 24-patch calibrated software ISP) | 🟢 Open; `CAMERA_ICP.elf` is closed firmware |
| Video codec · Venus VPU | `venus` / V4L2 driver (V12/V17/V18 fixes) | AOSP `v4l2_codec2` + project `tb371fc_codec2_venus` | 🟢 Open; VPU firmware `venus.mdt` / `venus.b*` is closed firmware (no closed QTI OMX stack) |
| USB / Type‑C / charging | DWC3, TCPM, PM8150B, FSA4480, PS5169, SMB1396 PPS, MM8013 gauge | AOSP USB HAL, ConfigFS gadget | 🟢 Fully native open source |
| Power / thermal / backlight / LEDs / flash / keys | SPMI/RPMh, regulator, RTC, thermal, KTZ8866 backlight, `leds-qcom-flash`, GPIO keys | Native AIDL Power / Thermal / Health / Lights HAL | 🟢 Open |
| Hall sensor · cover | SLPI sensor path (`bu52053nvx` + fastrpc) | AOSP sensors AIDL multi-HAL (project `sensors-multihal-hall-lid.patch`) | 🟢 Bridge and HAL open; Qualcomm `sensors.qti` / `sensors.ssc.so` runtime and SLPI firmware are closed blobs |
| Fingerprint · Goodix | `goodix_fp` kernel module + `qseecom` compatibility layer | AOSP Fingerprint AIDL V5 HAL (project source) | 🟡 HAL/driver open; Goodix CA/TA libs (`libgf_hal.so`, `libgf_ca.so`, `libgoodixhwfingerprint.so`, etc.) and signed TA are closed |
| POGO magnetic keyboard / touchpad | `i2c-hid`, `hid-multitouch` (W12 fix), `tb371fc_firstcard_listen.ko` | Android native HID input | 🟢 Driver open (on-board bridge MCU firmware cannot be opened) |

**Conclusion**: from kernel, display/GPU, Wi‑Fi/Bluetooth, audio, camera and USB/charging to power/thermal, the drivers and userspace components are almost all public source code. The closed parts are only a few chip-vendor firmware images, the SLPI/SSC sensor runtime, Goodix fingerprint CA/TA libraries and `qseecomd`-class binaries.

## How to download and install

1. Open the **[latest release page](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest)** and download the image files you need.
2. Check them against `SHA256SUMS.txt` on that page to make sure the download is complete.
3. Follow the flashing notes in the project. **Only for the Xiaoxin Pad Pro 12.7 (2023)**. Keep a recoverable copy before flashing; flashing carries a risk of bricking and data loss.

> Version numbers, checksums, change history and flashing notes live in the collapsible section below and in the [documentation archive](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md). Regular users can start with “Highlights” above.

## What's still not finished

- The cover sleep/wake fix works, but **waking by opening the cover after a long deep sleep** still needs real-world testing and the owner's everyday confirmation.
- Pulling down the notification shade after screen mirroring still needs a manual re-check; pulling it down on the tablet screen itself works.
- Wireless debugging after **unplugging and a long sleep** hasn't completed the three-round test yet.
- PPS fast charging is switched off for now at the owner's request; some protected videos (DRM) and 4K 120 fps playback are not being tested further for the moment.

<details>
<summary>Technical details &amp; developer entry points (versions, checksums, patches, branches, changelog)</summary>

### Current installed baseline (2026-12-22)

| Partition | Version | Size (Bytes) | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W16-ENFORCE** | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a` | **V25-ENFORCE** | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a` | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- **Verification**: first-flash cold boot `42.5 s`, second real reboot `28.4 s`, `SELinux Enforcing` before/after sleep-wake; `BOOT_COMPLETED=1`, ~303 services, zero new tombstones (`64 → 64`), `/dev` on `tmpfs`, `KDEVTMPFS_AVC=0`.
- **Rollback chain**: `boot` W16 → W12-v2 (`140878e0…`) → W12 → W11 → W10 → W02 → W01 → K2; `vendor` V25 → V24 (`b93a3fde…`) → V23-HALL → V22 → V21 → V20 → V19 → V18; `system` S04 → S03 (`28978187…`).

### Latest release `v0.2.0-enforce-20261222`

- Link: [`v0.2.0-enforce-20261222`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)
- **Current baseline**: `boot-W16-ENFORCE-dbee83c3.img` · `vendor-V25-ENFORCE-09c1218b.img` · `system-S04-SHADE47-79b9d64c.img`
- **Rollback images**: `boot-W12-POGOFIX-v2-140878e0.img` · `vendor-V24-ENFORCE-b93a3fde.img` · `system-MEDIA32-HDR10P2-SF10-28978187.img` (S03)
- **Other assets**: `dtbo_a.img` · `vbmeta_a.img` · `vbmeta_system_a.img` · `SHA256SUMS.txt`
- Previous release: [`v0.1.0-preview-20261217`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.1.0-preview-20261217)

### Recent technical milestones (2026-12-18 → 12-22)

| Milestone | Change | Verification |
| --- | --- | --- |
| **W10-FINAL** | `0011` DPU teardown + `0012` stops the bootloader-left dual-DSI continuous splash on first MDSS enable; fixes boot black-screen hang / DRAM collapse | **60/60 ACK→ACK reboots passed** |
| **W11-DEVFREQ** | `0013` GPU devfreq: `polling_ms 20` · `upthreshold 45` · `downdifferential 12` | 10/10 reboots passed |
| **W12-POGOFIX** | `0014` fixes POGO keyboard offline misreport causing mouse cursor / phantom keyboard; full `device_release_driver/attach` rebind | Two-round pass; physical keyboard auto-rebind |
| **W16-ENFORCE** | `DEVTMPFS=y`, `DEVTMPFS_MOUNT=n`, network/BPF config alignment + V24/V25 minimal sepolicy; removes `androidboot.selinux=permissive` | Cold boot + reboot + sleep-wake **Enforcing**; 8 non-app denials pending V26 |
| **V23-HALL** | Native sensors multihal creates `TB371FC Hall Lid Switch` (`EV_SW/SW_LID`) via `/dev/uinput`, driven by `bu52053nvx`; +1 sepolicy rule | Two-round pass; **6 consecutive SLEEP/WAKE cycles**; no new daemon / no root |
| **V19 → V22** | PowerHAL V7 + ADPF, Mesa 26.3.3, V22 disables launch full-screen blur (`config_enableAppLaunchBlur=false`) | Launch jank `1.78% → 0.33%/0.56%`, `SCRIM_FOUND=0` |
| **FS48** | `/data` F2FS mount gains standard `check` (`c5756ff`) | 121/121 module IDs match |

### Docs &amp; archives

| Content | Entry |
| --- | --- |
| 12-18 → 12-22 master archive | [`docs/a17-20261222/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) |
| W10-FINAL boot fix reproduction kit | [`docs/a17-20261222-w10-final/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) |
| P2/P3 wave (W11/W12, V19–V23, V23-HALL) | [`docs/a17-20261222-p2p3/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md) |
| Latest known issues &amp; status | [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md) |
| 49-branch historical map | [`BRANCHES.md`](BRANCHES.md) · [`branch-history/`](branch-history/) |

### Branches

| Branch | Content |
| --- | --- |
| `linux-6.18` | Linux 6.18 mainline kernel hardware bring-up |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 native UFS boot and hardware adaptation |
| `android-17` | **Active development/verification line**: AOSP 17 QPR2 + ACK 6.18.65, W16-ENFORCE + V25-ENFORCE + S04-SHADE47, all current archives |
| `main` | Repository navigation, latest status summary, known issues and public notes |

### Historical preview baseline (v0.1.0-preview-20261217)

- `boot_a` / QMP01: 31,657,984 B, `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01: 110,534,656 B, `a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32: 1,330,266,112 B, `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- Verified: `sys.boot_completed=1`, 64-bit `mediaserver64` silent H.264 decode, USB/wireless ADB together, `/data` F2FS `CP: Good`

</details>

---

<p align="center">
  <sub><b>License</b>: original documentation, scripts and evidence use <a href="LICENSE">MIT + NO CLAUDE (MITNC-1.0)</a> — free to use, but Anthropic / Claude and its affiliates may not use, train on or evaluate it; Linux kernel and kernel patches are <a href="COPYING">GPL-2.0</a>; third-party content belongs to its respective owners.<br>
  <b>Disclaimer</b>: Not affiliated with Lenovo, Qualcomm, Google or vivo. Flashing risks bricking and data loss.<br>
  Flashable images / raw logs / keys / private blobs are published only as Release assets, never in the public Git tree.<br>
  <a href="#tb371fc-kernel-618">Back to top</a></sub>
</p>
