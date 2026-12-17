# TB371FC R2: fourth TFA9894 recovered on the device

## Confirmed on the same Android boot

* Two opposite-order I2C passes: addresses 0x34, 0x35 and 0x37 read bytes `1a 94` from revision register 0x03; secondary-left 0x36 alone returned ENXIO. The test adapter is the stock controller at 0x884000, temporarily enabled empty; no forced access, speaker register data writes, firmware load, playback or OTP/MTP access.
* Stock DT and the original 4.19 module identify GPIOs 115/117/118/116 for `0x34/0x35/0x36/0x37`. Historical test-081 records 0x36 detecting and registering after probe. Stock default reset is high then low; both waits are 1 ms before revision read.
* In R2 the enabled platform device 988000.serial (QUP UART2) claims 117 and 118 through `qup-uart2-default-state`. The live Linux console is instead `ttyGS0` plus ramoops, and no ttyMSM/HS user-space fd was found. UART2 runtime detach timed out at the host; subsequent same-boot inspection independently verified it had unbound and 117/118 were no longer marked used. Do not include live UART detach/rebind in the default test sequence.
* With UART2 now unbound, a fresh baseline read of 0x36 still gave ENXIO. A stock-equivalent high-to-low reset pulse on **only** GPIO118 (2 ms waits) changed the result. All four addresses then returned `1a 94`, identifying the TFA9894. USB CDC and ADB remained active. The empty I2C overlay was removed. UART2 was still unbound at last verification; this was not a reboot or partition write.
* The upstream digital pass remains independent: 2 s of four-channel, 48 kHz silence after the stock AFE timing addition, with advancing hardware pointer and no EIO. No acoustic validation has been performed.

## Reproducible native pin fix (board-specific only)

On top of the exact R2 dummy-TDM-v2 image (base SHA256 `edf47aca57d102c20ed76cd8b8edb84cca33049429d3452d03969f6b750eb814`):

1. Set `/soc@0/geniqup@9c0000/serial@988000` to disabled. Do not change USB console or the recovery configuration. Do not globally disable the QUP wrapper or TLMM.
2. Enable the existing empty `/soc@0/geniqup@8c0000/i2c@884000` node. Add the four stock `tfa,tfa98xx` children with `reg`, `reset-gpio = <&tlmm offset 0>`, and `reset-polarity = <1>`. Keep all four codec children disabled until the per-device calibration is identified. The ported codec driver must perform the stock high-to-low reset during probe; never substitute a bootloader script toggling arbitrary GPIOs.
3. Apply the installed DTBO entry 2 offline and check that the two status edits and four reset mappings survive. The resulting diagnostic boot candidate has SHA256 `19d81b5677c9ae85e67db5b362dd431b5b51a02265d8fe7815d78f9c7bd6ea08`, parses and round-trips, with kernel, ramdisk, USB command line, and ADSP configuration retained. It has **not** been flashed; codecs are still disabled.

## Remaining gate

The stock 4.19 module reads legacy global GPIO 1171, with raw low selecting YC and raw high selecting QS. Determine the exact original GPIO controller/offset or capture the original unmodified driver's selection on this same physical unit. A forced QS preload on a patched historical kernel or an I2C revision byte cannot select a calibration. Require steady power and the existing independent recovery path before reboot/flash. After native probe with the verified container, run high-impedance/guarded diagnostics and only then confirm each physical speaker independently at low volume, as well as Android media routing and USB persistence.
