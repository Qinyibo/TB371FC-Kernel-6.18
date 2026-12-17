# Android-to-Q6 64-bit service host trial

The diagnostic boot-only image `b35ca0cb785a56883f0d7f9570e692a62eddb2ee484627f5704f97328e183a5f` changed the early overlay to a 64-bit service host and a guarded ACDB-free Q6 diagnostic adapter. Android mapped the expected replacement HAL, and recorded StartAudioService at 51 ms. The next recorded stage was StartSoundTriggerMiddlewareService, followed by a pre-watchdog warning. Boot was not complete in the 150-second window; the trace does not distinguish the exact downstream blocker. There was no proof of Android playback traversing Q6 and all four amp nodes remained disabled.

Restored only boot_a to the previously validated `d9f0edc8063414812d75ed943fbd9f9a50c0fdd8f2c2922871e727f807426ba4`. Same-device readback matched. Android boot completion was observed between kernel uptimes 23.58 and 36.55 seconds. The browser loop resumed and AudioFlinger frames increased from 178560 to 277440. These frames prove Android loop activity on the rollback image only, not physical sound or Q6 playback.

Next controlled delta: keep the original ELF32 audio host (`54959448a1fb708574a037024a981bee739c60c202a3fc0d3309dd59e2f2879b`) and its service registrations, replace only `/vendor/lib/hw/audio.primary.kona.so` via the early overlay, and verify that AudioFlinger drives the diagnostic PCM hardware pointer without enabling physical amplifiers.
