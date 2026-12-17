# Q6ASM front end: live diagnosis and fix

The ADSP/QRTR/APR test registered driver clients for core (4:3), AFE (4:4), ASM (4:7) and ADM (4:8). Loading the corresponding QDSP6 and ALSA modules alone left ALSA with only the timer and no cards. AFE DAIs and ADM routing bound; the ASM `dais` platform device did not.

Live kernel evidence: ASM `dais` attached to IOMMU group 14 with its existing `0x1801` stream; its own driver then reported `No dais found in DT` and returned `-22`. The exact kernel's q6asm-dais binding and parser require at least one DAI child. Our previous dummy-card candidate only configured the AFE backend and linked a presumed ASM front end, so the card would not have registered on that version. Do not disable IOMMU or patch the user-space HAL for this error.

A validated volatile overlay added precisely `dai@0 { reg = <0>; direction = <2>; };` to the existing Q6ASM dais node. Applying it and binding q6asm-dai succeeded immediately on the same boot, with ADSP running, all APR clients present and USB configured. This did not enable power amps or authorize playback. The overlay is a diagnostic, not a shipping module.

For reproducible boot, the dummy-TDM v2 image corrects the same missing MultiMedia1 receive DAI. Existing IOMMU mapping, kernel and initramfs unchanged; stock DTBO index 2 composition verified. Local 96 MiB candidate SHA-256 `edf47aca57d102c20ed76cd8b8edb84cca33049429d3452d03969f6b750eb814`. Do not use the earlier dummy candidate. The corrected full image had not been run when this note was written; the single-node change was tested live through the overlay.
