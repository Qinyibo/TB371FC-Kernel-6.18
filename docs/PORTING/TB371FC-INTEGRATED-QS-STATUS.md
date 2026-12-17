# TB371FC integration: native UFS plus QS speaker baseline

- Native UFS collaborator head: eefeb897d21ee725dde62bc8f99d6e8b36cb0252. Keep the USB/ADSP, SLPI/FastRPC sensors and rotation, POGO, active stylus, Bluetooth/charger and Tianma display work and documents. The 144 Hz report records user confirmation on the separate build and gaps in automated measurements. Do not infer regression results for this integration.
- QS speaker parent: 700b52f. Preserve the [diagnostic deltas](../../patches/tb371fc/audio-qs-sequential/README.md) and [4/4 sequential evidence](../../evidence/audio/tb371fc-qs-four-audible-sequential.md). The three deltas independently reproduce the tested C and DTS files; the DTS round-trips through dtc. No proprietary firmware, boot images or calibration data were added for audio.
- Preserve legacy files rather than applying the collaborator's mass deletion. Preserve the prior coordination file; no new flash permissions are implied. Retain the old test121b config for existing references alongside the new full config.

## What is not verified

The previous four tones used an isolated ALSA diagnostic card, with only one amplifier bound at a time. That does not test a native Android application's routing, four simultaneous outputs or recovery after suspend. Keeping the patches in this branch does not apply them to the collaborator's boot image. The native UFS packer takes a prebuilt board DTB, kernel, modules and vendor tree; a complete integrated candidate must be built from pinned matching inputs.

The safe bring-up order is: (1) validate Android media through a real HAL and Q6 PCM with physical output gated, including fast/deep-buffer and teardown; (2) reproduce 4/4 sequentially on the integrated UFS build with correct primary TDM pin ownership and the verified factory calibration guard; (3) qualify shared bus/feedback ownership and apply the full board speaker route without changing factory calibration; (4) verify a normal Android stereo file drives all four outputs as intended, including left/right, first sound after cold open, stop/restart and suspend/resume. Reserve release status until those checks pass on the same integrated image.

## Combined-build pinmux hook

The native UFS packer has an explicit `QS_PINMUX_DIAG=1` option. It ports
only the vetted primary TDM pin groups into the AFE consumer's default state,
allocating a phandle in the candidate DTB. It refuses unknown topology and
does not change amp status or the Android route. The helper was compared
against the tested DTB for all four pin groups, unchanged amplifier status,
idempotence and input hash rejection. Run only on a matched build environment;
this is not a speaker release enable flag.
