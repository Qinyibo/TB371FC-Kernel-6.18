# TB371FC: first confirmed audible output on QS 0x34

- Same supervised test as 7065148, with main TDM pinctrl actually bound and a 1.000 s leading silence. Diagnostic boot SHA256 `0e2d34c8df72cc433fe174af98000774a3051dffa7c67a188a5bdf17c9531b17`.
- Runtime debugfs verified the q6afe-dai device owned GPIO138/139/140/141 as mi2s0_sck/data0/data1/ws. Board pin definitions matched the running stock FDT's active configuration; neither data pin forced output-high. This diagnostic default state is not yet a production playback/sleep state machine.
- Only I2C 15-0034 enabled; 35–37 explicitly disabled. Factory QS profile 0 at 48 kHz. Same short 500 Hz waveform/level as the silent trial; 1 s lead-in, 1.5 s total, 4-channel S16_LE source with active PCM channels 0–1. WAV SHA256 `15974e68e774b08ec29481d51783b6b338c91998ac811eead08b35bceb4163bc`.
- `mute_stream=0` at 53.430414 s; DSP start returned 0 at 53.809013 s; UNMUTE returned 0 at 53.811727 s (+381.313 ms); mute request at 54.917720 s. ALSA hw_ptr advanced to 70080; player exit 0; PCM closed.
- Listener confirmed “有了！” during the quiet window before the rollback reboot. This is actual audible output, not a boot sound or a software/clock-return proxy. No independent analog capture or direct clock measurement. Since both fixture timing and pin binding differed, this test does not isolate them individually.
- Scope: one verified amplifier path, not 4/4 and not released. Next: independently map and qualify 0x35–0x37, preserve factory protection/calibration, then exercise four together and check playback stop/sleep-resume.
