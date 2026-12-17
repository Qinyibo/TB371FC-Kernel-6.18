# TB371FC R2 ADSP: first live pass with built-in firmware

2026-12-05. Independent TWRP 3.7.1_12-0 was reached over USB after the known bootloader recovery route. Boot, DTBO and recovery baseline hashes matched. Only `boot_a` was changed, to the verified built-in firmware diagnostic (`66c2fb32acf444a898bf34325ca161ea30bf572ca1583e4989de7a5cc502ec43`). It was read back before starting. No change to recovery, DTBO, Android volumes or boot chain. No amplifier was driven.

| Kernel uptime | CDC evidence |
| ---: | --- |
| 4.037722 s | remoteproc0 ADSP available |
| 4.037821 s | booted firmware request `adsp.mdt`, 8,220 bytes |
| 4.155504 s | remote processor ADSP now up |
| 5.042684 s | early probe reports `running` |
| 5.042741 s | early probe hands off to Android |

Independent Android probe at 110.14 s: `sys.boot_completed=1`, remoteproc0 name `adsp` and state `running`, wired UDC configured. This proves the new firmware route clears the observed lookup/start gate; it does not claim four-speaker sound, an ALSA card, or a stable production image. Do not restore a userspace stub to address this gate. Continue with APR/ADSP service enumeration, then a digital-only PCM and separately qualified amp configuration.
