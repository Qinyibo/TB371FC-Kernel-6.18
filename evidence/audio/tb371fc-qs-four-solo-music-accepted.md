# TB371FC standalone QS: per-amplifier ten-second music acceptance

The user listened to each amplifier in turn and explicitly accepted this run
on 2026-12-06. This followed [normal Android four-speaker music acceptance](tb371fc-qs-android-music-verified.md) in the same boot. Each clip contained 1.0 s leading silence, a 10-second music segment, and 0.5 s trailing silence. Just one driver was bound for each clip; order below uses factory labels, not a new physical corner mapping.

| Order | Amplifier | Factory label | Sinks | Result |
| --- | --- | --- | --- | --- |
| 1 | 0x34 | pri_l | 0/1 | Pass |
| 2 | 0x37 | pri_r | 0/1 | Pass |
| 3 | 0x36 | sec_l | 2/3 | Pass |
| 4 | 0x35 | sec_r | 2/3 | Pass |

All four passed factory calibration verification, DSP start, unmute (rc=0),
clock/PLL/no-lost-clock checks, and stop/mute. Status immediately after each
unmute was 0x385e. No MTP write was performed. The Android playback modules
and MultiMedia1 mixer route were restored; android_media=Y, mixer On and
PCM closed. The tablet was not rebooted during the sequence. Automatic
startup of the media modules on a later reboot remains a separate task.
