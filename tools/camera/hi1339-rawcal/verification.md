# Device verification

Final build: original Aperture camera ID 1, camera IDs 0 and 1 both registered, preview advanced 4 to 38 across the four-second sample, buffer errors=0.
Third-party Camera2: JPEG plus H.264 encoder Surface in one session, two successive front camera opens. JPEG passed marker/length checks and encoded output used monotonic presentation timestamps. The reported profile rate is advertised, not measured.

~~~text
CAMERA=1 CODEC_SIZES=[1920x1440, 1920x1080, 1600x1200, 1440x1080, 1280x960, 1280x720, 960x720, 640x480, 320x240]
TRY default chosen=c2.android.avc.encoder
JPEG_PASS 320x240 bytes=16178
ENCODE_PASS default n=40 bytes=416554 camera=40 errors=0
TRY c2.android.avc.encoder chosen=c2.android.avc.encoder
JPEG_PASS 320x240 bytes=16215
ENCODE_PASS c2.android.avc.encoder n=40 bytes=416113 camera=40 errors=0
PROBE_END
~~~

No final full-resolution native re-shoot, multi-illuminant verification, prolonged footage, or reboot persistence is claimed.
