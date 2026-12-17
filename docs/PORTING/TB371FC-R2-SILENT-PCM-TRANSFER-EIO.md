# TB371FC R2: silent PCM transfer diagnosis

On the same ADSP/APR-positive boot, replaced the enumeration-only card with a digital dummy-codec card for bounded silent PCM tests. No amp codec was attached; confirmed no TFA/WSA module or bound amp I2C device. Routed MultiMedia1 to the primary TDM backend and submitted a four-channel, 48 kHz, S16_LE file containing only zero samples.

- `HW_PARAMS`, `PREPARE` and the first `WRITEI_FRAMES` return 0. Hardware pointer stayed at 0 with `appl_ptr=5760`. The next write returned `EIO` after 133 ms despite tinyplay exiting 0. Do not count this as playback.
- Instrumented Q6ASM DAI: RUN_DONE (0x1008) arrived; initial APR write returned 0. WRITE_DONE (0x1009) appeared only after the write wait had timed out, around 260 ms after RUN_DONE, adjacent to EOS.
- A single-variable 320 ms ALSA-buffer contrast (1920 x 8 frames) did not fix it: application pointer reached 15360, hardware pointer stayed at 0, and tinyplay again reported failure. WRITE_DONE appeared around 692 ms after RUN_DONE, adjacent to EOS. This refutes a fixed small startup delay as a sufficient explanation; an orderly run needs advancing hardware position before teardown.
- Active AFE DAI node has no per-port board timing properties. Compare an otherwise identical silent run after adding the stock primary TDM DT parameters and reprobe only the AFE DAI. Do not disable IOMMU, substitute production policy, or connect unqualified amplifiers.

The instrumented Q6ASM DAI and test card were unloaded after each test. The baseline Q6ASM DAI and enumeration-only card were restored, ADSP and wired UDC stayed online. Hardware speaker calibration is still unconfirmed.
