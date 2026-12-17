# TB371FC first physical TFA9894: factory QS accepted with output locked

Physical board, active boot slot A, Linux 6.18.65 Android, only 15-0034 enabled. This is **not** a speaker playback result.

- QS file on the actual read-only Android vendor overlay: 26,245 bytes, SHA256 `a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81`.
- With `firmware_class.path=/vendor/firmware`, the existing firmware callback still reported it could not read the file.
- A live probe on the same kernel compared the exact file by APIs without a codec or a sound-card: `kernel_read_file_from_path_initns: -ENOENT`; `kernel_read_file_from_path: 26245`; init-root lookup through `/proc/1/root` also returned `-ENOENT`. The live Android caller view has the mounted vendor overlay. The transport loop remained running during this comparison.
- [Locked diagnostic source patch](https://github.com/Qinyibo/TB371FC-Kernel-Evolution/commit/5c8a347ffa34719dfda249d54366d3bf02ad8e6b): use the fixed QS path from the Android attachment context, bound the read size, keep the existing container parser and all DSP/output locks. No firmware blob is included in Git. Codec verifier matched all 79 imported CRCs.
- Hardware result, monotonic time `36.596969s`: `tfa98xx 15-0034: TB371FC: QS file validated; DSP/output remain locked`. ALSA `TB371FC-First-TFA9894-Preflight` registered; all other amplifier nodes disabled; lock `Y`, PCM `closed`. Sentinel `ONE_AMP_CARD_QS_VALIDATED_LOCKED`.
- Test image SHA256 `27d51309caaf0bb3ae74886b2c85c03a2f82a96501cd10b1bf9bcf2c77f3eb16`, loaded codec module SHA256 `8fee21cb3c7eaa2f0f6e82dd797570722d139e206168c04e0fdf69dbd5ab7884`. Restored the pinned S32 diagnostic boot hash `abd30bdfc5e11df2f872e1807448e590fa388b9bc1936c82f59a7a734a8e4241`, confirmed Android boot and original browser loop; frames advanced 214080 to 312000. No physical output was attempted.
- Next gate: one supervised bounded 0x34 audition with explicit opt-in and mute/stop verification. The locked diagnostic's fixed caller-context exception is not intended as the permanent multi-speaker delivery solution.
