# WCD938x capture on TB371FC

Apply 0005 with git apply --unidiff-zero after 0004 in hardware/interfaces.
XsdcConversion.cpp publishes the local built-in microphone as bottom.
The primary stream previously selected playback C0D0 for this address.

    1949.860 E TB371FCPrimaryRoute: Unexpected board PCM C0D0 (capture)
    1949.860 E AHAL_Stream: cycle: start failed: -19

The board maps that input to C0D2. The 2026-12-12 AAudio test ran as
shell and retained only aggregate energy. Compile audio-loop.c with the
Android arm64 NDK compiler, -O2 -laaudio -lm. Run on a quiet device with
media volume low and both PCM nodes idle. Success requires 10 dB contrast
per segment. No intelligible speech assessment was performed.

    147.698 proxy_open(card:0 device:0 PCM_OUT)
    147.715 proxy_open(card:0 device:2 PCM_IN)
    149.333 TB371FC_GROUP: all four unmuted
    AudioOut_D MIXER Standby: no Frames written: 77824
    AudioIn_1E RECORD Standby: no Frames read: 69632
    direction=0 device=2
    direction=1 device=5
    900 Hz contrast 46.2 dB
    1400 Hz contrast 46.9 dB

Both PCMs ran at 48 kHz S16_LE (four output slots and mono capture)
and both closed after the test. APEX 0004+0005 changed only the service
binary. All 29 needed libraries and 389 named imports matched the previous
service. Vendor changed only build.prop and the APEX, 3213 labels verified.

    apex 202aa6634e2e40a2c657831d0a63bc95faefd5a22ed1ee88e8448e50dfd57f82
    vendor_a 554713088 bytes read back in TWRP
    aca5fffa0a1d5e97d0a90dc466e70d5b0eb6b6dbdfa4b3df4a18a6d43196683d

The 90-second boot monitor expired. USB appeared at 110.4 seconds, then
sys.boot_completed reached 1. The stale UFS mount waits remain open.
