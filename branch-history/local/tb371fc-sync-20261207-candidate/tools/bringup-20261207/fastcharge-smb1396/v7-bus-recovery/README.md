# TB371FC V7 charging diagnostic candidate, 2026-12-07

Not a charging fix, not flashed. The boot only enables the known board bus
at /soc@0/geniqup@8c0000/i2c@888000 and carries the collaborator's 400 kHz
timing. Kernel and ramdisk are byte-for-byte V7. The actual DTBO table
index 2 applies offline and changes only those two DT properties.
Rollback is stock-for-this-test V7 boot_a (input to rebuild.py).

Live V7: both plug orientations on the user-confirmed PPS wall source
remain default, without a contract. TCPM waits 310 ms for source
capabilities and sees TX failed on its recovery request before two hard
resets. IRQ counters at inspection: msg-rx 0, msg-tx 0, msg-tx-failed 9,
sig-tx 6. SMB5 effective AICL settled at 500 mA; MM8013 showed net
discharge ~1.1 A and capacity fell from 14 to 13 percent.
SMB1396 module loaded but has no attached client; target I2C controller
disabled in active FDT. Enabling this bus cannot fix the missing basic PD
messages. No protectors, limits or power contracts were overridden.
Use exact collaborator PD PHY/TCPM binaries and board power/IRQ/pinmux
inputs to isolate the precontract fault separately. Acceptance requires
actual 5 V fallback charging at idle when source capacity permits,
contract and pump readback under compatible PPS, rising uAh over minutes,
normal fallback on detach, and both cable orientations and USB data.

Offline repro: from an empty working folder run
`python3 /path/to/rebuild-v7-pps-bus.py /path/to/v7/boot_a.img` with
`fdtget` and `fdtput` available. The input is hash-gated. Output image
SHA-256: `25f7643cc56090874aa4b55b79e96db6f38a5570bb0c17d2dd575f4a9bd80c18`.

PD PHY supply had an active 3.072 V consumer on vreg_l2a at inspection.
This is within the 2.8–3.3 V range declared by the Linux 6.18 PD PHY
source and is not evidence that PHY traffic is electrically valid.
No supply voltage change is justified by the present evidence.
