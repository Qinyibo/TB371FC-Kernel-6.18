# TB371FC R2 audio: DS / Grok handoff review and fastest next test

2026-12-05. Separate older 072–076 observations from current installed R2. Do not treat an offline build, Binder service registration, or an A/B stub as speaker playback.

| Source | Carry forward | Do not carry forward unchanged |
| --- | --- | --- |
| DS Audio Policy offline and shared cross-review | 076 had independent missing module payload and card topology. Check ADSP, APR/Q6/ASoC and actual ALSA card in that order. Stock reset GPIO and primary TDM wire facts are useful. | 076 AudioPolicy registration stall is not the current R2 blocker. A diagnostic stub or policy XML rewrite cannot restore physical audio. |
| [Grok audio handoff](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/blob/fbfcd30dc47730e978afeff111d8c407ab784bf9/docs/PORTING/2026-11-29-grok-offline-a16/AUDIO-HANDOFF.md) | Four TFA9894, primary TDM, 0x34–0x37, codec protection and absence of old playback proof. | Do not blindly load QS or use 6.12 transport modules in ACK. The exact vendor module proves the selector rule but not the device strap level. |
| [Hardware offline branch](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/tree/b388615d522156290e3505147af409c8183a3810/research/hardware-audio) | Read-only inventory, verify real card before low-volume playback. | WSA nodes from a partial overlay are not proof of the active speaker path. Merged vendor DT, deployed QRD mixer path and four explicit TFA I2C nodes outweigh that hypothesis. |
| Offline 32-bit HAL control | Useful only if actual HAL behavior is wrong once a kernel card exists. | Control outputs no sound. Do not replace real HAL or claim it is a fix. |

Live R2: boot complete, USB configured, ADSP disabled, no ALSA card, both media.audio_policy and media.audio_flinger registered. lshal shows default HIDL 6.0 DevicesFactory and EffectsFactory; vendor service maps `/vendor/lib/hw/android.hardware.audio@6.0-impl.so` and `/vendor/lib/hw/audio.primary.kona.so`. Missing default AIDL was previously considered a suspicious signal; this check shows it is not the reason for no sound in current legacy R2.

### Decision

Prior PAS tests made it to firmware lookup but failed at `-ENOENT`. Test the verified built-in ADSP firmware image in isolation; use existing TWRP and original R2 boot for rollback, not unsupported fastboot temporary boot. Capture MDT/PAS/SCM and remoteproc before changing APR or Android. A new load/SCM error is valuable evidence; a successful remoteproc is not yet ALSA. Then use the software-only diagnostic card, validate native LPASS and the primary TDM link before enabling any real amp. For physical output add board TLMM pinmux, correctly named reset GPIO properties, verified container/address-to-channel mapping, MTP write protection, and per-channel playback. Preserve call transition tests. Keep DTBO, system, vendor, data and boot-chain images unchanged in the initial PAS experiment.
