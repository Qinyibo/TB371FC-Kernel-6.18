# TB371FC R2: live ALSA card and PCM enumeration

2026-12-05: the same built-in-ADSP test boot reached the ALSA playback-device gate **without rebooting after the initial ADSP test**.

1. ADSP passed built-in MDT startup; the independent Android sample confirmed running remoteproc and configured USB.
2. Bringing up the already-present `rpmsg:IPCRTR` via ABI-checked `qrtr-smd` enumerated all four APR services. Qualified Q6 and ALSA modules were loaded, no physical amplifiers or pinctrl changes were used in that step.
3. The missing Q6ASM `dai@0` was added via a narrowly scoped volatile overlay and existing q6asm-dai driver then bound successfully.
4. The temporary digital-only ASoC card registered using dummy components with an explicit startup veto. At device uptime 722.275647 s the kernel reported the card registered; Android had `/proc/asound/cards` card 0 `TB371FC-Q6-Digital-Probe`, `/proc/asound/pcm` entry `00-00: MultiMedia1 (*) : : playback 1`, and nodes `controlC0` and `pcmC0D0p`. ADSP remained running and UDC configured.

The source is supplied for reproducibility, not production. The live Q6ASM node and card disappear on restart. The real board card, four selected/calibrated TFA codecs, actual PCM stream/clock behavior, Android routing and physical sound are unverified. **Do not interpret playback-device enumeration or the presence of pcmC0D0p as playback.** This card deliberately rejects PCM opens and cannot drive the speakers. The main boot partition remains the known ADSP diagnostic; DTBO, recovery and Android partitions were not changed. The next boot-portable software-card image must be the Q6ASM-fixed v2, not the earlier incomplete fixture.
