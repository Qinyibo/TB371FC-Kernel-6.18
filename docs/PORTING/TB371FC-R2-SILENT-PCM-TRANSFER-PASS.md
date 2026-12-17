# TB371FC R2: silent four-channel PCM transferred on hardware

The earlier PCM EIO was reproduced twice with the same real board and software-only codec path, including the larger ALSA buffer. It was fixed in the live A/B by adding stock primary AFE TDM port properties (including `tdm-sync-src=1`) and reprobe of just the AFE DAI. We did not enlarge the buffer or substitute the HAL, and did not change IOMMU. The correction is the board timing description as a set; this run does not isolate each field or prove physical slot polarity.

- Input fixed: 2 seconds, 4 channels, 48,000 Hz, S16_LE, 768,000 bytes of zeros. Default test buffering reused (5,760 frames).
- Prior negative: hw_ptr stayed zero; WRITEI_FRAMES returned EIO; deferred DSP completions appeared near EOS even at 320 ms.
- Corrected positive: ALSA reached RUNNING with hardware pointer 11520 → 25920 → 40320 → 54720 → 69120 → 83520, and application pointer advanced consistently. No tinyplay playback error; the file completed. First DSP WRITE_DONE arrived 5.74 ms after RUN_DONE, then about every 30 ms.
- Same Android boot, identical verified boot image and original q6asm-dai restored after diagnostic tracing. AFE correction remains volatile in the session; software enumeration-only card restored. DSP remained running and wired USB configured.
- The host-only dummy-TDM v2 image already combines the explicit AFE port description and playback-only Q6ASM node; its offline hash is `edf47aca57d102c20ed76cd8b8edb84cca33049429d3452d03969f6b750eb814`. Do not confuse this full image with the live overlay proof.

These tests prove DSP-side streaming and hardware-pointer progress through a software codec substitute, not a measured electrical TDM wire or sound from the four amplifiers. Keep the QS/YC identity, physical bus/clock and MTP safety gates. The test module defaults to rejecting PCM opens and contains no physical codec bindings. Local OEM firmware, module binaries and original traces are not redistributed.
