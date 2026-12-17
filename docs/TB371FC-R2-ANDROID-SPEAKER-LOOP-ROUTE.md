# R2 Android browser → speaker: live boundary

The tablet fetched the test MP3 itself over USB loopback (HTTP 200, 88,607 bytes). The browser loop plays; AudioFlinger associated it with Jelly. On the active speaker output, frames written advanced 5,337,120 → 5,443,200 over successive samples. The only ALSA playback substream (card 0, MultiMedia1) stayed closed both times, and no TFA codec driver was bound. Android's logical Speaker label and increasing HAL counter do not establish delivery to the ADSP PCM or a physical speaker. The loop is a convenient observation tool, not the repair.

Separately, DocumentsUI cannot access this build's shared storage: Android volume emulated;0 is UNMOUNTABLE, MediaProvider reports external_primary missing, and /dev/fuse is absent with CONFIG_FUSE_FS=m. The test file was present and hash-verified; USB loopback bypasses only the storage issue. Do not remount user storage or modify data in the speaker experiment.

## Android integration acceptance (in order)

1. Prove selected QS/YC container on this exact unit under original 4.19 or by a proven GPIO mapping, independently of patched forced QS preload. Keep the speaker DSP untouched without that result.
2. Apply the UART2/pin fix, keep USB CDC/ADB available, pass all four TFA9894 readbacks after boot, then use the exact calibrated four-codec ASoC card and stock protection. No shortcut around protection or OTP/MTP.
3. Confirm the stock board-specific QRD mapping against the live HAL. The generic mixer_paths.xml speaker path is SoundWire/WSA and not the four TFA9894 route. The QRD speaker path explicitly selects Primary TDM, four channels, S32_LE and 48 kHz; the relevant front-end mixer names include PRI_TDM_RX_0 Audio Mixer MultiMedia1 (deep buffer) and MultiMedia5 (low latency). The currently enumerated diagnostic card did not expose these exact stock TDM routing/format controls. Don't just edit Android policy's logical Speaker label.
4. With the real card and a quiet test mode, require browser track active, advancing physical PCM hardware pointer, four initialized/protected codec endpoints and separate audible acceptance for all speakers. The stereo loop is not a four-independent-channel acceptance test.

Reference: [TB371FC 6.12 board DTS](https://github.com/oproskyrin/TB371FC-6.12/blob/main/mainline-port/arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc.dts) documents the same four reset lines and distinct containers. The known successful reference script uses a fixed QS container on its own setup; that is evidence for sequencing and machine-driver wiring, not for the variant of this unit.
