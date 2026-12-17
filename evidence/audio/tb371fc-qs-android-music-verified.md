# TB371FC standalone four-QS Android music playback: device verified

2026-12-06 CST. User listened to one music excerpt through the standard Jelly
browser / Android media path and reported normal output. No tinyplay, shell
PCM client, collaborator image, calibration write, or live HAL restart was
used for this music pass.

The initial Android attempt had real AudioFlinger writes but a closed PCM.
The previously reused bridge deliberately required the virtual card
TB371FCTDMDiagn and all physical amp nodes disabled. The corrected ARM ELF32
HAL from d014591 requires the physical TB371FCFirstTFA card and its four QS
nodes, retains stereo interleaving L/R/L/R and reports a failed ALSA open
instead of simulating success. It was loaded from a cold boot.

- Verified boot_a SHA-256: 07adf92ecdb9034fd642c6ce5afa64cac2a171a29f91df5cb382c5d8ca6bc55a.
- HAL SHA-256: face6e04cbe4ae8d63b1d33562071e7e96ef2d2982cec12449da4fbe18d6532f.
- PCM RUNNING; hw_ptr advanced 427680 to 478080 in 1.050 s (~48 kHz).
- Four factory calibrations passed; all DSP starts and unmute calls returned
  0. At uptime 53.750591 the driver logged all four unmuted. From the first
  unmute request at 52.192398 to the final amp was about 1.56 seconds.
- Music was audible per the tester. After ending the browsing session, PCM
  was closed and all four devices logged a supervised stop and mute.
- The HAL is packaged in boot_a, but the two physical sound modules and
  mixer were registered for this boot. Automatic re-registration after
  reboot, ordinary short sounds, and suspend/resume still require testing.
