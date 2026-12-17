# TB371FC V7: PD recovery R2

Two driver bugs were found on the silence-and-retry path. On both
connector orientations, TCPM logged zero source capability frames,
then a timed-out request and a Hard Reset signal. The PMIC raised
sig-tx, but TCPM waited its full ~100 ms transmit timeout. The shipped
driver selects the Cable Reset frame type for both reset requests and
does not signal transmit completion on sig-tx.

Use Hard Reset frame type zero per the original Qualcomm PHY driver:
https://android.googlesource.com/kernel/msm/+/60813d833345781e71c4f6f8b4e8afcdff442f19/drivers/usb/pd/qpnp-pdphy.c
Return success to TCPM only on the signal TX IRQ for a pending signal.
A successfully transmitted signal is not evidence of a PD contract.
First-attach packet reception and actual battery charging remain
unverified. Do not increase ICL, alter PDOs, or bypass protection.

The original OOT qcom_pmic_tcpm reference module matches V7 .text
SHA-256 24f49a45ed999bae9c6dc35a94137c8ab0c6b5fecf6c0e901f49097076fa70d4.
Rebuild as ARM64 with the original prepared 6.18.65 output and Android
clang r596125, applying the included patch to the OOT source first.
Patched module build and modpost passed; all 51 imported symbol CRCs
match the installed V7 boot module. Run repack.py with the hash-gated
bus-only boot and new module. It preserves the boot kernel and DTB and
replaces exactly one CPIO entry. Bus-only DTB validation is documented
in the adjacent v7-bus-recovery directory.

No device write was made. When battery and recovery path permit, test
this as a controlled boot, compare against V7 on the same charger and
cable, verify both orientations, successful fixed PD then PPS if
advertised, actual rising fuel gauge charge counter at idle, detach
and USB data. If first RX still fails, do not label PPS fixed; capture
PD PHY receive/IRQ state and compare to stock with the same cable.
