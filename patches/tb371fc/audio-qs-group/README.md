# TB371FC standalone four-QS synchronized diagnostic candidate

Base: 700b52f (our known-good sequential QS test, no collaborator images).
Apply group-tfa.patch and group-card.patch atop the sequential diagnostic
source deltas. Default behavior is unchanged. Both modules require explicit
qs_group=1 for this test; the machine PCM still requires the supervised
test task name and a separate playback opt-in.

The group keeps the verified QS calibration guard and no MTP write-back.
Starts serialize; the group does not unmute unless all four members are
actively ready with the expected sinks, unique factory feedback slots and
external clock. A partial unmute error requests mute on the entire group.

Built against the exact diagnostic 6.18.65 kernel with Android Clang/LLD
22.0.2 r596125. Imported symbol CRCs match: codec 80, machine 23.
Compiled, not yet tested on four active amps. No Android media acceptance
is implied. The previous diagnostic DTB/boot image applies unchanged; its
boot SHA-256 is 81836d3f817273145c22336decf5fa933340c48f4ba61e3be0477b0e866aeb48.
The WAV is a one-shot four-channel 48 kHz S16LE tone with 2.5 s leading
silence and a peak of 1024/32768. Firmware is never added here.
