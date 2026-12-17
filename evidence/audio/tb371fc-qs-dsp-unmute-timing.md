# TB371FC 0x34 supervised QS music audition: startup latency observed
- 55.642429 `mute_stream=0 direction=0`; 55.642454 init work (FW OK, playback active); 55.644394 DSP start.
- 56.022698 DSP start returned 0; 56.025420 UNMUTE returned 0; 56.088772 mute_stream=1. 382.991 ms from unmute request to UNMUTE return, 378.304 ms spent in DSP start, 63.352 ms from UNMUTE return to mute request.
- PCM RUNNING, hw_ptr sampled 1920 to 21120. The WAV stimulus lasts about 100 ms after 120 ms leading digital silence. User explicitly reported no audible output in the quiet-separated trial. Software UNMUTE success is not independent analog, BCLK, or on-wire sample timing proof.
- Next discriminating experiment: only lengthen the lead-in to at least 850 ms, hold waveform/level/100ms pulse/routing/calibration constant. If still silent with adequate observed time after UNMUTE, read chip clock/lock/TDM status before considering board-specific routing.
- Stable boot_a and digital browser loop restored, hw_ptr 214560 -> 263520.
