# TB371FC: FE opens and clocks configured; 0x34 codec rejects hw_params

The locked single-amp candidate booted at 34.86 s, only 0x34 enabled, confirmed factory QS accepted. Before the single bounded tone:
- `TB371FC_PCM: FE startup allowed task=tb371fc-beep`
- `TB371FC_PCM: BE clock rc=0`
- `ASoC error (-22): at snd_soc_dai_hw_params() on tfa98xx-aif-f-34`
- The stream closed with mute requested. The waveform did not play. Restore verified the old S32 diagnostic boot and browser loop, 197760 → 277440 frames.

The diagnostic disables writable stock controls (including calibration); their original initialization also populated the profile list consumed by hw_params. The candidate now uses only the unique factory music preset read directly from validated QS, requiring address 0x34, playback, 48 kHz, four channels and S32_LE, while retaining the MTP/automatic recalibration prohibition. Independent offline parsing of the exact hashed container confirmed device 0x34 profile index 0 is uniquely `music` with AUDFS index 8 (48 kHz). Driver built against 79 matching ABI CRCs, SHA256 `3fee3e1da44f67cd466160434d39b16d5e4d53d5922ddf39d77cc78762238513`. The change is built but not yet exercised on the tablet.
