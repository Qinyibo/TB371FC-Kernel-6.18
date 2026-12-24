<div align="center">

# TB371FC Kernel 6.18

**Lenovo Xiaoxin Pad Pro 12.7 (2023) · SM8250-AC `kona` · Linux 6.18 / ACK 6.18.65 · Android 17 QPR2**

[![Android](https://img.shields.io/badge/Android-17%20QPR2-3DDC84?logo=android&logoColor=white)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/tree/android-17)
[![Kernel](https://img.shields.io/badge/Kernel-ACK%206.18.65-0B5FFF?logo=linux&logoColor=white)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/tree/android-17)
[![SELinux](https://img.shields.io/badge/SELinux-Enforcing-success)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)
[![Release](https://img.shields.io/github/v/release/Qinyibo/TB371FC-Kernel-6.18?label=release&color=blue)](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest)
[![License](https://img.shields.io/badge/License-GPL--2.0-yellow)](COPYING)

[简体中文](README.md) · [**English**](README.en.md) · [日本語](README.ja.md)

[⬇️ Latest release](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest) · [📚 Archives](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) · [🧾 Known issues](KNOWN-ISSUES.md) · [🌿 Branches](BRANCHES.md)

</div>

---

> **Current status (installed 2026-12-22)**: `W16-ENFORCE` + `V25-ENFORCE` + `S04-SHADE47` · **SELinux Enforcing** · cold boot `42.5 s` / second reboot `28.4 s` / sleep-wake passed · zero new tombstones

## ✨ Highlights

| Area | Current capability |
| --- | --- |
| 🚀 **Boot reliability** | W10-FINAL eliminates intermittent boot black-screen hangs / DRAM throughput collapse: **60/60 consecutive ACK→ACK reboots passed** |
| 🛡️ **Security** | **SELinux Enforcing** (W16-ENFORCE + V25-ENFORCE), `/dev` on tmpfs, `KDEVTMPFS_AVC=0` |
| 🖥️ **Display / HDR** | 144 Hz · AB30 10-bit composition · HDR10 / HLG / HDR10+ (`[2,3,4]`, 420.0 / 0.323 nits) · 10-bit EGL |
| 🎵 **Audio** | 4× TFA9894 speakers + **JamesDSP** native AIDL speaker mount (Effect ID 19) |
| 🎬 **Media** | Venus V4L2 HDR10+ · HEVC Main hardware encode V11 (16/16 HEVC + 10/10 AVC) · V18 CSD fix |
| ⚡ **Performance** | PowerHAL V7 + ADPF · Mesa 26.3.3 / Vulkan 1.3.363 (190 extensions) · W11 GPU devfreq · V22 no-launch-blur |
| ⌨️ **Peripherals** | POGO keyboard/touchpad (W12-POGOFIX) · **Hall sensor cover lid (V23-HALL fixed)** · USB tethering / MTP / PTP · camera / flash / stylus |
| 🧰 **Flashing** | One-click `flash-tb371fc.ps1` / `.sh` synced to the latest baseline; default `enforce`, optional `permissive` fallback; DryRun and rollback drills passed |

## 🚀 Latest release

**[`v0.2.0-enforce-20261222`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.2.0-enforce-20261222)** — *TB371FC 6.18 + Android 17 QPR2 — W16-ENFORCE / V25-ENFORCE / S04-SHADE47 (2026-12-22)*

- **Current baseline**: `boot-W16-ENFORCE-dbee83c3.img` · `vendor-V25-ENFORCE-09c1218b.img` · `system-S04-SHADE47-79b9d64c.img`
- **Rollback images**: `boot-W12-POGOFIX-v2-140878e0.img` · `vendor-V24-ENFORCE-b93a3fde.img` · `system-MEDIA32-HDR10P2-SF10-28978187.img` (S03)
- **Other assets**: `dtbo_a.img` · `vbmeta_a.img` · `vbmeta_system_a.img` · `SHA256SUMS.txt`
- Previous release: [`v0.1.0-preview-20261217`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.1.0-preview-20261217) (first preview: QMP01 / PNO01 / MEDIA32)

## 📦 Current baseline (2026-12-22)

| Partition | Version | Size (Bytes) | SHA-256 |
| --- | --- | ---: | --- |
| `boot_a` | **W16-ENFORCE** | 31,686,656 | `dbee83c3ac462c0e21116872e4b4a9f82768ee4b5816229504614fc00e6338fe` |
| `vendor_a` | **V25-ENFORCE** | 111,837,184 | `09c1218b2ef1b6df027bf614df10ff6b597b3f2c6447a31fad83ba1fd6fc9b4b` |
| `system_a` | **S04-SHADE47** | 1,329,352,704 | `79b9d64c74b8d5d24a8e319fa58b614b8ef8112f13e208af6d042ccd4e2502cd` |

- **Verified**: first-flash cold boot `42.5 s`, second real reboot `28.4 s`, `Enforcing` before/after sleep-wake; `BOOT_COMPLETED=1`, ~303 services, zero new tombstones (`64 → 64`).
- **Rollback chain**: `boot` W16 → W12-v2 (`140878e0…`) → W12 → W11 → W10 → W02 → W01 → K2; `vendor` V25 → V24 (`b93a3fde…`) → V23-HALL → V22 → V21 → V20 → V19 → V18; `system` S04 → S03 (`28978187…`).

## 🛠️ Kernel & system progress (2026-12-18 → 2026-12-22)

| Milestone | Change | Verification |
| --- | --- | --- |
| **W10-FINAL** | `0011` DPU teardown + `0012` halts the bootloader-left dual-DSI continuous splash on first MDSS enable; fixes boot black-screen hang / DRAM throughput collapse | **60/60 ACK→ACK reboots passed** |
| **W11-DEVFREQ** | `0013` GPU devfreq: `polling_ms 20` · `upthreshold 45` · `downdifferential 12` | 10/10 reboots passed, `power_v2_probe` 0 failures |
| **W12-POGOFIX** | `0014` fixes POGO keyboard offline misreport / boot mouse cursor / phantom hard keyboard; full `device_release_driver/attach` rebind | Two-round pass; physical keyboard auto-rebind `status=0x03 online=1` |
| **W16-ENFORCE** | `DEVTMPFS=y`, `DEVTMPFS_MOUNT=n`, `NET_SCH_INGRESS=y`, `NET_CLS_BPF=y` + 7 netfilter options; V24/V25 minimal sepolicy | Cold boot + reboot + sleep-wake **Enforcing**; 8 non-app denials pending V26 |
| **V23-HALL** | Native sensors multihal creates `TB371FC Hall Lid Switch` (`EV_SW/SW_LID`) via `/dev/uinput`, driven by `bu52053nvx`; +1 sepolicy rule | Two-round pass; Pass 2 captured **6 consecutive SLEEP/WAKE cycles**; no new daemon / no root |
| **V19 → V22** | PowerHAL V7 + ADPF · Mesa 26.3.3 · V22 disables launch full-screen blur (`config_enableAppLaunchBlur=false`) | Launch jank `1.78% → 0.33%/0.56%`, `SCRIM_FOUND=0` |
| **FS48** | `/data` F2FS mount gains standard `check` (`c5756ff`) | 121/121 module IDs match; past historical recurrence window |

> Full patches, receipts and repro scripts: [`docs/a17-20261222-w10-final/`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) and [`docs/a17-20261222-p2p3/`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md). W13–W16 process records live in the private dev repo and handoff `HANDOFF-20261222.md`.

## 📚 Documentation & archives

| Content | Entry |
| --- | --- |
| 12-18 → 12-22 master archive (status / handoffs / queue / patches / evidence) | [`docs/a17-20261222/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md) |
| W10-FINAL boot fix reproduction kit | [`docs/a17-20261222-w10-final/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-w10-final/README.md) |
| P2/P3 wave (W11/W12, V19–V23, V23-HALL) | [`docs/a17-20261222-p2p3/README.md`](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222-p2p3/README.md) |
| Latest known issues & status | [`KNOWN-ISSUES.md`](KNOWN-ISSUES.md) |
| 49-branch historical map | [`BRANCHES.md`](BRANCHES.md) · [`branch-history/`](branch-history/) |

## 🌿 Branches

| Branch | Content |
| --- | --- |
| `linux-6.18` | Linux 6.18 mainline kernel hardware bring-up (display, touch, Adreno 650, PCIe/WLAN, UFS, etc.) |
| `android-16` | ACK 6.18.65 + Android 16 / LineageOS 23 native UFS boot and hardware adaptation |
| `android-17` | **Active development/verification line**: AOSP 17 QPR2 + ACK 6.18.65, W16-ENFORCE + V25-ENFORCE + S04-SHADE47, all current archives |
| `main` | Repository navigation, latest status summary, known issues and public notes |

## ⚠️ Still pending confirmation

- `#HALL`: V23-HALL fixed and verified twice; **owner's daily lid feel** and **lid-open wake after long s2idle deep sleep** remain to be confirmed.
- `#47`: manual three-stage check around real cast mirroring (on-device notification shade pull-down passed).
- `#08D`: unplugged long-sleep (>10–60 min) 3-round wireless ADB test and power draw; short-sleep W02+V12 passed.
- `#10C`: PPS / SMB1396 stays `enable=N` (paused by owner's request).
- SELinux V26 still to add minimal rules for 8 non-app `permissive=0` denials; `#24` Widevine / 4K120 etc. frozen under P2 sign-off.

<details>
<summary>📜 Historical preview baseline (v0.1.0-preview-20261217)</summary>

- `boot_a` / QMP01: 31,657,984 B, `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
- `vendor_a` / PNO01: 110,534,656 B, `a3e011a718688dafda9c812d358dd755025c1e47d4e49ed14d1d16550572874c`
- `system_a` / MEDIA32: 1,330,266,112 B, `c1861cbf3741c8b14115235eb17f593832d35102734425c219599d6e8a2352bf`
- Verified: `sys.boot_completed=1`, 64-bit `mediaserver64` silent H.264 decode, USB/wireless ADB together, `/data` F2FS `CP: Good`

</details>

---

<div align="center">

**License**: [GPL-2.0](COPYING) (kernel and kernel patches) · docs/scripts for project description and reproduction only  
**Disclaimer**: Not affiliated with Lenovo, Qualcomm, Google or vivo. Flashing risks bricking and data loss.  
Flashable images / raw logs / keys / private blobs are published only as Release assets, never in the public Git tree.

[⬆️ Back to top](#tb371fc-kernel-618) · [简体中文](README.md) · [日本語](README.ja.md)

</div>
