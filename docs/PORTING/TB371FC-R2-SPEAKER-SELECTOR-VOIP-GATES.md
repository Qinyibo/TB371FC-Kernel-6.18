# TB371FC four-speaker calibration and VoIP gates

2026-12-05. Read-only audit. No amplifier reset, module installation, playback, GPIO configuration, or reboot.

## Exact stock selector on this unit's vendor payload

Three archived copies of the unstripped `audio_tfa98xx.ko` and the module file in the tablet's installed vendor partition have SHA-256 `6b6a96b3e3ce2278c38655e426a6f819274bd51892aae5b32e76e25c041003ba` (4.19.231-perf+ module vermagic). The installed file is evidence of provenance, not evidence of a running stock driver under ACK.

The disassembly calls `gpio_to_desc(1171)`, configures the input, and reads its **raw** value. In the branch at stock module text offset `0x56c`, zero selects `fw_name_first` and nonzero selects `fw_name_second`. The data relocations resolve the defaults as **0 → YC; 1 → QS**. An unavailable descriptor or failed read takes the separate **QS fallback**, so a QS fallback is not evidence that the board strap is high. A nonempty firmware override can skip detection.

The [pinned 6.12 reference](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/docs/AUDIO_PORT.md) matches this binary. The [other downstream implementation](https://github.com/smith-dog/kernel-tb371fc/commit/a24e0c456fc23a582fbf4cdcefcdb6d6d2c01bd8) maps levels in the opposite direction and reports a [different unit selecting YC](https://github.com/smith-dog/kernel-tb371fc/commit/175b9825d670d205a19f499faedbc59520469585). Do not inherit that mapping or either author's chosen container. None of 1,375 screened capture text artifacts had the exact stock selection or fallback message. A modified p249 preload of QS was found, but says only what was placed in cache. The level on this board stays unverified. Do not use legacy global GPIO number 1171 as an ACK GPIO offset. At the next safe validation window, first match the real stock selection log or resolve the physical controller/line and verify its raw level before amplifier activation. Leave MTP/calibration write guards in force.

## VoIP test, separate from ordinary media

Both R2 copies of Android's vendor audio policy (identical SHA-256 `58cb492024a77638c65a95c0780d5d6ff172ca2645e33b3d24f1336b59d51ba0`) route `voip_rx` to Speaker and advertise PCM16 at 8/16/32/48 kHz with MONO, STEREO and QUAD masks. That is the Android front-end policy, not the HAL's eventual choice or the DSP-to-amplifier wire format. The stock QRD speaker mixer independently specifies four slots at 48 kHz with an S32_LE payload. Verify the HAL's selected route/format/channels and the backend frame separately. Do not remove Android masks or narrow the wire slots as a guess.

The exact guarded ACK codec source initializes `dynamicTDMmode=-1`; the audited codec C translation units contained no assignment to 3. Both `hw_params` and boot-time DSP initialization call the dynamic-width helper only if mode is 3. That helper would program **16-bit slots for 16-bit PCM** instead of the board's four 32-bit slots if enabled. This is a conditional regression risk, not proof the current candidate triggers it. See the [same-model VoIP failure report](https://github.com/smith-dog/kernel-tb371fc/issues/1).

Only after PAS, digital PCM, calibration and isolated speaker gates pass: quiet media → low-volume controlled VoIP playback → media again. Record selected policy/HAL path, PCM rate/format/mask, DSP TDM frame/slots, amp health and clean return to media. Stop immediately on buzzing, pitch/rate mismatch, unexpected amplifier fault or channel duplication. Do not contact an external recipient just to drive this test; use a controlled local test path if available.
