# TB371FC standalone QS: Android media routing preflight

- Base boot image: existing four-sequential build, SHA-256 81836d3f817273145c22336decf5fa933340c48f4ba61e3be0477b0e866aeb48.
- Runtime opt-in: QS group codec plus four-codec machine with android_media=1. The four expected QS indices bound; MultiMedia1 was registered as card 0 / playback PCM 0, and its PRIMARY_TDM_RX_0 mixer switch read back On.
- Existing Android audio HAL and system media process were left in place. Its vendor library hash matched the known Android-to-Q6 build. No raw PCM or test audio was played, and the PCM was closed after setup.
- Scope: device preflight of this boot only. Normal music playback, four-amplifier mute/unmute behavior, physical stereo balance and persistence after reboot are not yet validated.
