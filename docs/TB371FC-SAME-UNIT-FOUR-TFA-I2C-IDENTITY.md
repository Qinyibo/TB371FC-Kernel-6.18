# Same-unit four amplifier silicon IDs

Tested on the same-device `abd30bdfc5e11df2f872e1807448e590fa388b9bc1936c82f59a7a734a8e4241` S32 virtual backend, boot ID `723f62dc-3ef1-44ab-b0b7-bf2bff1f5c1b`. Resolved i2c-15 to `/soc@0/geniqup@8c0000/i2c@884000` before each check. All four amp nodes were still disabled and no codec driver attached. Each check was a combined transaction: send just revision register address `0x03`, then read two bytes. No register value was written, no reset GPIO was toggled, no firmware was downloaded, and no playback was directed to the chips.

| Address | Revision bytes | Container name |
| --- | --- | --- |
| 0x34 | `1a 94` | `pri_l` |
| 0x35 | `1a 94` | `sec_r` |
| 0x36 | `1a 94` | `sec_l` |
| 0x37 | `1a 94` | `pri_r` |

Low-byte `0x94` is the TFA9894 ID checked by the staged driver's revision switch. This confirms all four chips answer on the expected I2C controller without first rewriting reset, MTP or routing. The virtual PCM remained RUNNING (hardware pointer >10 million frames at last observation). QS determination is in `TB371FC-SAME-UNIT-QS-CALIBRATION-EVIDENCE.md`. All physical audio remains unproven.

Do not use the general codec driver's ordinary firmware callback as a no-sound preflight: `tfa98xx_container_loaded` preloads a DSP profile via `tfa98xx_tfa_start` even before a playback stream. A future guarded playback candidate must make physical startup explicit and separate from Android's automated browser loop; validate mute/stop and permanent calibration write protection first.
