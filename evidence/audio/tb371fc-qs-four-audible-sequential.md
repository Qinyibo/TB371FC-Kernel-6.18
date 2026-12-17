# TB371FC: four distinct QS amplifier paths audible, one at a time

2026-12-05, supervised diagnostic at the device. The listener reported four short tones ("四声") and asked to repeat to localize their physical positions. This confirms four individually enabled amplifier paths, not physical corner mapping or simultaneous speaker operation.

In one boot, pinctrl debugfs confirmed the q6afe-dai device owned GPIO138/139/140/141 as mi2s0_sck/data0/data1/ws. Each stage bound only the selected chip, loaded the stock `tfa98xx_QS.cnt`, selected unique `music` profile 0 at 48 kHz, and required valid factory calibration before DSP start. No writable calibration controls or diagnostic MTP writeback path. Source was 4-channel S16, with 1 second leading silence and the same 500 Hz pulse in the applicable 32-bit BE slot pair. PCM closed and the amplifier was stopped before the next stage.

| # | I2C | Factory label | TDM sinks | OTC/EX | RE25 raw | Request to UNMUTE |
|---|---|---|---|---|---|---|
| 1 | 0x34 | pri_l | 0/1 | 1/1 | 6593 | 381.470 ms |
| 2 | 0x37 | pri_r | 0/1 | 1/1 | 6955 | 381.571 ms |
| 3 | 0x36 | sec_l | 2/3 | 1/1 | 6815 | 381.649 ms |
| 4 | 0x35 | sec_r | 2/3 | 1/1 | 7028 | 381.713 ms |

All four returned DSP start=0 and UNMUTE=0; read status 0x385e with CLKS=1, PLLS=1, NOCLK=0, AMPS=1; runtime TDM sink register agreed with the stock configuration in all four cases. The listening window ended before the separate reboot. These readings are not an independent acoustic channel measurement.

- Boot SHA256: `81836d3f817273145c22336decf5fa933340c48f4ba61e3be0477b0e866aeb48`.
- TFA module SHA256: `3ae528c8d7f8cabda22e422d4779c4c6a6945c2075194587f70201b57ea2c8b0`.
- Machine module SHA256: `e4b59ba2eaf7543d1f1a1e7356f459485517a750a7b8ca918fa5413ac20b3186`.
- Matched Android Clang/LLD 22.0.2 r596125; 80 + 23 imported CRCs matched the tested kernel.
- Outstanding: map physical positions by listening, validate concurrent playback and routing, Android media path, stop/restart behavior, cold boot and suspend/resume. Diagnostic boot is not a release.
