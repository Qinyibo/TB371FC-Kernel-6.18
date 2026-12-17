# TB371FC QS: four individually audible paths (diagnostic only)

The three deltas here reproduce the codec and machine source used for the prior supervised test and the semantic DTB changes. See [runtime evidence](../../../evidence/audio/tb371fc-qs-four-audible-sequential.md). This is not an Android speaker HAL route or approval to enable four amps concurrently.

- tfa: apply to the locked QS single-amp music diagnostic codec source.
- card: apply to the single-amp first-listen machine diagnostic source.
- dts: apply to a dtc decompilation (a/tb371fc.dts) of the single-amp locked diagnostic DTB SHA-256 67ed86bf3c7477067680e4c05b6d33e7bcc7c1eb592eaaf4d55a21e85b4d23ce. The tested DTB SHA-256 was 86f247bd9b0fd428519aa8c6a88797a37cd88111f2dab12e4665050aca675405. A dtc round-trip can differ in binary layout. For a new DTB, port the changes by node identity, not by applying raw numeric phandle 0x114.
- Runtime regression: pulse after 1 s of silence; test 0x34, 0x37 on slots 0/1 then 0x36, 0x35 on slots 2/3. Bind only one amp at a time, confirm pre-existing factory calibration, verify clock/unmute, close and stop before switching. Do not write MTP. Do not force GPIO139 or GPIO140 to drive high.

For Android media acceptance, test the integrated build, not the old diagnostic image: normal app playback via AudioFlinger to the physical BE; verify left/right on both banks and all four speakers, startup and stop/restart, and suspend/resume. Do not enable the multi-amp route by removing the diagnostic lockouts: first qualify the factory QS slot map, reset/calibration handling, shared TDM output ownership and safe startup/teardown.
