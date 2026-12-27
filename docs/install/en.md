# TB371FC · RC2 clean install

[简体中文](zh.md) · **English** · [日本語](ja.md) · [한국어](ko.md) · [Русский](ru.md)

[TB371FC](../../README.en.md) · [RC2 prerelease](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.3.0-rc2) · Android 17 QPR2 · ACK 6.18.65

> [!WARNING]
> **A clean install erases internal storage and replaces the OS. A first install on a second tablet has yet to be verified.**

## 1. Before you start

Use a test unit you can restore. Check the label for **Lenovo Xiaoxin Pad Pro 12.7 (2023, Snapdragon 870), TB371FC / spinel**. A 4.19 kernel alone does not establish compatibility.

The bootloader must already be unlocked. Slot A must contain compatible Lenovo firmware, with intact `persist` calibration and a standard 12 GiB `super` partition. Stop if you cannot confirm the firmware, the physical layout has changed or an OTA merge is in progress. The preflight checks sizes and state but cannot inspect all firmware contents.

Back up to a PC, open a few files to verify the backup and have a matching stock rescue package and recovery procedure ready. Installation replaces `super` shared by both slots, `boot_a`, `dtbo_a`, `vbmeta_a`, `vbmeta_system_a` and `metadata`, wipes `userdata` and activates A. Switching to B will not restore the old system. The installer cannot back up, unlock or roll back automatically. Leave the bootloader unlocked.

## 2. PC and download

Use Windows 10/11 x64, .NET Framework 4.8, at least 4 GB free and working Bootloader and Android ADB drivers. Platform tools are included. Charge the tablet to at least 60%. Plug in the PC, disable automatic sleep, remove the memory card and disconnect docks and other devices. Use a direct USB data cable.

Download the installer and its checksum from the [RC2 prerelease](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/tag/v0.3.0-rc2). Skip the developer kit, the GitHub Source code archives and loose images from earlier releases.

**Download** · [TB371FC_A17_618_RC2.zip](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_A17_618_RC2.zip) · 1,480,357,038 B · [Checksum](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_A17_618_RC2.zip.sha256)

Open PowerShell in the download folder. Compare the result with both the first field in the checksum file and the value below, ignoring letter case. Stop on any mismatch.

```powershell
Get-FileHash -Algorithm SHA256 .\TB371FC_A17_618_RC2.zip
```

**SHA-256** `7841e61c97515768eadf72614655fe0220ab1256b1f961bd2ebca57a4edf97dd`

Extract the entire ZIP into a short writable path such as `C:\TB371FC`. Keep the folders together. Verify the source and hash before opening the locally built, unsigned `START.exe`.

## 3. Chinese menu translated

| Menu | Action |
| ---: | --- |
| **1** | Clean install with a full wipe. At the confirmation prompt, press Enter with no text to cancel. |
| **2** | Run 55 read-only checks once Android has started. |
| **3** | Verify local files without connecting a device. |
| **4** | Check the device in bootloader Fastboot without writing partitions. |
| **5** | Restore the optional screen-off network setting. Requires ADB consent and a separate `PNO` confirmation. |

## 4. Install

1. Choose **3** to check the extracted files. Hold Volume Down during restart to enter **bootloader Fastboot**. If you see `fastbootd`, select `Reboot to bootloader`. TWRP is not required. Reopen the installer, choose **4** and check the result. Verify slot A firmware even if B is active.
2. After backing up and passing preflight, reopen the program and choose **1**. To authorize a full wipe, type `ERASE TB371FC` for a standard install. To also request the screen-off network setting used on the test tablet, type `ERASE TB371FC PNO` instead. Use only one phrase.
3. Wait for the transfers, wipe and automatic reboot. Keep the cable and power connected. Leave the window open and do not switch modes. Creating encrypted storage can take several minutes. Unlock the screen and authorize USB debugging only on a trusted PC.

> **PNO** sets `wifi/software_pno_enabled` to `true` once if the key is missing. Existing values are preserved. It may help find saved networks after a screen-off disconnect and may increase battery use. If you miss the first ADB prompt, use **5** later without reinstalling.

## 5. Check the result and troubleshoot

Connect to Wi-Fi, enable Bluetooth and choose **2**. `通过` means passed, `待查` needs investigation, `异常` indicates a fault and `可选` is optional. See `Logs`. A successful Fastboot transfer cannot confirm that Android booted or that the entire partition was read back.

Try web access and screen-off reconnection, USB file transfer and OTG, both cameras, speakers, stylus, fingerprint, rotation, 144 Hz and sleep/wake. Cold boot once more. Expect USB 2.0 for a direct PC connection. PPS is off by default.

If the home screen appears but the PC cannot see the tablet, check the cable, ADB driver, debugging authorization and USB file transfer mode. Retry **2** without wiping. If flashing stops, keep the unit in Fastboot if possible, save the logs and follow the stock rescue procedure. Do not relock.

[Report an issue](https://github.com/Qinyibo/TB371FC-Kernel-6.18/issues/new) · Report the model, original OS, previous slot, exact failed step and redacted `Logs`. Remove serial numbers, account details and network identifiers.

---

### Developer kit

The developer kit includes the W16 configuration, symbol table, device tree and a separate `overlay.ko`. The module has not been load-tested on the tablet. RC2 does not install it.

[TB371FC_W16_Kernel_Kit.zip](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_W16_Kernel_Kit.zip) · 360,363,497 B · [Checksum](https://github.com/Qinyibo/TB371FC-Kernel-6.18/releases/download/v0.3.0-rc2/TB371FC_W16_Kernel_Kit.zip.sha256)

**SHA-256** `ddc709b8ff593444b6d8d532728dae29db0cb9faf9dfaa5028884436fca47575`
