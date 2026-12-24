<p align="center">
  <img src="./assets/readme/hero.en.svg" width="100%" alt="TB371FC Kernel 6.18 — Android 17 + Linux 6.18 for Lenovo Xiaoxin Pad Pro 12.7: SELinux Enforcing, 144 Hz HDR10+ display, four speakers with native JamesDSP audio, keyboard, stylus and cover sleep/wake">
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

**In short: bringing a Lenovo Xiaoxin Pad Pro 12.7 (2023) up to Android 17 and Linux 6.18, and making it work as well as it did out of the box.**

The official software for this tablet is no longer getting new Android versions. The **mission** of this project is simple: don't let a perfectly good tablet be left behind. We use open, clean, checkable methods to bring a new system and kernel to it, so the screen, touch, sound, Wi‑Fi, keyboard, stylus, cover and every other piece of hardware keep working — with proof for every step, a way back if something goes wrong, and notes good enough for someone else to reproduce.

Three things we care about:

- **The whole tablet really works**: from the screen, touch and sound to Wi‑Fi, keyboard, stylus, cover and camera, every part is tested on the real device.
- **Security is really on**: the system's security protection (SELinux) stays in full enforcing mode after startup, restart, sleep and wake — it isn't switched off just to make flashing easier.
- **Nothing held together with “glue”**: each problem is fixed inside the native component responsible for it — no extra background daemons, wrapper layers or mystery black-box patches.

## What can it do now?

- **Reliable boot**: the occasional black-screen hang at startup is fixed; **60 out of 60** repeated restarts passed.
- **Security turned on**: the system's security protection (SELinux) stays in enforcing mode through cold boot, restart, sleep and wake.
- **Display**: smooth 144 Hz screen, HDR video and 10-bit color support.
- **Sound**: all four speakers work, and the built-in audio processing runs without stutter.
- **Video**: hardware decoding/encoding works; HDR videos on Bilibili play properly.
- **Smoothness**: app-launch animations are cleaner, and high-refresh scrolling feels better.
- **Keyboard & cover**: the magnetic keyboard and touchpad work; **closing the cover sleeps the tablet and opening it wakes the screen** — fixed.
- **Other accessories**: stylus, USB network sharing, file transfer, camera, flash, Wi‑Fi and Bluetooth all work.

## How to download and install

1. Open the **[latest release page](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/latest)** and download the image files you need.
2. Check them against `SHA256SUMS.txt` on that page to make sure the download is complete.
3. Follow the flashing notes in the project. **Only for the Xiaoxin Pad Pro 12.7 (2023)**. Keep a recoverable copy before flashing; flashing carries a risk of bricking and data loss.

> Version numbers, checksums, change history and flashing notes live in the collapsible section below and in the [documentation archive](https://github.com/Qinyibo/TB371FC-Kernel-6.18/blob/android-17/docs/a17-20261222/README.md). Regular users can start with “What can it do now?” above.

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
  <sub><b>License</b>: <a href="COPYING">GPL-2.0</a> (kernel and kernel patches) · docs/scripts for project description and reproduction only<br>
  <b>Disclaimer</b>: Not affiliated with Lenovo, Qualcomm, Google or vivo. Flashing risks bricking and data loss.<br>
  Flashable images / raw logs / keys / private blobs are published only as Release assets, never in the public Git tree.<br>
  <a href="#tb371fc-kernel-618">Back to top</a></sub>
</p>
