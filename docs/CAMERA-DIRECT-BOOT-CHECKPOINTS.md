# TB371FC camera: direct-boot probe checkpoints

## Verified on target tablet, 2026-12-06 (UTC+08:00)

- CAMCC-only: cam_cc-sm8250 bound after direct boot; Android remained boot-complete.
- CCI0-only: i2c-qcom-cci bound to ac4f000.cci and registered two adapters.
- Rear ID-only: S5K4H7 bound to CCI0 bus 0 address 0x10. Driver probe requires ID 0x487b from register 0x0000. Sensor subsequently runtime-suspended and Android remained boot-complete. CCI1, CAMSS, front, flash and actuator stayed off. No frames captured.

Only boot_a was written. Known-good QS media and the recovery partition were retained; no data partition was written. Keep CSI frames, Camera2 preview, and JPEG as distinct subsequent gates.

## CAMSS registration (08:54)

The rear-only CAMSS image booted, qcom-camss bound, and Android reached boot completion.
Observed /dev/media0, 14 VFE video nodes and the S5K4H7 subdevice.
The known-good boot_a image was written successfully via Fastboot. The host did not
observe ADB or Fastboot on the subsequent reboot, so on-device readback and audio
restore are pending for this last round. No frame or Camera2 API test was run.

The raw probe compiles for Android arm64 and can inspect the topology without
streaming. In streaming mode it checks only queue status, sizes and sequence
numbers; it never reads pixels or writes images.

## RAW capture and recovery verification (09:02-09:05)

After manual entry to Fastboot, a standard reboot with no extra flash returned
Android on the QS baseline. Readback of boot_a matched the approved image;
QS audio was restored without playback. This confirms the earlier rollback write.

The rear RAW probe then succeeded using the previously verified rear CAMSS image:
S5K4H7 -> CSIPHY0 -> CSID0 -> VFE0 RDI0 -> video0. Three consecutive RAW10
3264x2448 buffers completed without an error flag, each 9987840 bytes, sequence
0/1/2. The probe never maps or reads the pixels. This verifies kernel frame
delivery, not colour, live Android preview, JPEG, or the front camera.
