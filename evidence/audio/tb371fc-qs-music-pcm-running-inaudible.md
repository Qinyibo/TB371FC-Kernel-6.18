# TB371FC 0x34: factory music hardware parameters pass; no sound heard

Two supervised single-amp trials accepted the validated factory QS music preset (index 0, 48 kHz, 32-bit backend, analog stage not verified). In the second trial the FE reported RUNNING, hw_ptr advanced 2880 → 19200, and the driver logged mute requested at close. The cleanup script left a 22-second quiet interval after unloading before rollback. The user explicitly heard no sound during the separated audition interval.

The software clock call returned zero, not an electrical measurement. The build did not expose dynamic debug; current logs do not show whether the unmute request, DSP work, DSP start completion or hardware unmute occurred. Neither a successful ALSA run nor mute requested proves an analog state. Next minimal gate: instrument the existing callbacks, without changing waveform/format/gain/calibration or repeating blindly.

Original verified boot_a and digital loop restored; hw_ptr advanced 216000 → 264960 after rollback. The preceding hw_params failure is no longer reproduced with the factory-music module.
