# A17 M1 playback, 2026-12-12

Apply aosp17/patches/0003-tb371fc-primary-audio.patch with git apply
--unidiff-zero in hardware/interfaces at ad6c3f901a7d9bcd7129c59c6b2bd59348c8e356.
The product selects tb371fc_audio.board_routes. Build com.android.hardware.audio.
Use the signed Soong output for the APEX. The product staging directory held
an older copy when this test was run.

Audio APEX SHA-256 91db4e9ebb72f6e825c19250c7b13f586e0e49fdc2ddb309485ab9f52e8dbab8
replaced only the primary executable in the 78-entry payload. The signer,
AVB verification, 29 dependencies, imports and SELinux label were checked.
All other vendor files including the power policy were unchanged, 3213
entries, zero unlabeled. TWRP readback matched the 554713088-byte vendor
983a6bab0252ffdd7e986ee9cd51b50059c8d192a68ae460d5ef57f63bcf2821.
Live service SHA-256 9d2dda0098dba4a73012b60c23c60a7b27dbdf992c4f84cf70ab36300c0c5d58.

The primary stream returns unknown position on a failed timestamp query
without permanently shutting down transfers. com.luna.music 44.1 kHz
track 56 was active in every sample in luna.csv. The mixer wrote at 48 kHz,
PCM0 ran at 4 channels S16_LE. No 8192/8640 stall was seen. The idle
track 58 had nonzero underruns. Presentation timestamp warnings remain.
TFA9894 addresses 34, 35, 36 and 37 returned UNMUTE rc=0 at uptime
355.297636, 355.300137, 355.304287 and 355.307458. The user heard music.

With the camera at the top, Surface ROTATION_90, isolated TDM slots
0/1/2/3 were heard at top left, top right, bottom left and bottom right.
See [speaker rotation](rotation.md) and [microphone capture](capture.md)
for the follow-up device results.
