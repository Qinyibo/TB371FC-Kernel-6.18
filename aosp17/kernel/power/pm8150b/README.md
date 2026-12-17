# TB371FC PM8150B static enumeration

The former tb371fc_pmic2_pd.ko created SPMI 0-02 dynamically. The
in-tree SPMI bus enumerates available children and pmic-spmi populates
the subdevices. The board now owns this declaration. Do not load the
old module alongside it. No change to the device's dtbo partition.

Type-C interrupts and regulator topology follow the prepared ACK
arch/arm64/boot/dts/qcom/pm8150b.dtsi (6b1a128be49696e738ea7ad93ecc2cc80131e21051e4f9f282db48edb60e2d90).
Sink policy is identical to the previous runtime node. All properties
of pmic@2, the VBUS regulator, Type-C port and connector matched when
comparing the old runtime overlay and the new boot DTB, both composed
offline with the actual dtbo index 2. ADC channels 7 and 8 follow
401970773 hardware/tb371fc/patches/12-board.patch. No charger node or
new charging policy is enabled.

## Offline reproduction

On an isolated Linux ext4 build directory as root with the AOSP boot
image tools, dtc 1.7.0, cpp, GNU cpio and gzip, run

    bash build-pmic.sh "$PERFETTO122_BOOT" "$ACK_SRC" "$NEW_DIRECTORY"

The input is pinned to the M1 image at ed78d5740. This is an incremental
recipe. The dtsi is board source, while the rest of the board DT and
ramdisk still depend on the pinned boot input. Retain the original
license notices. Board fragment compilation adds no dtc warnings to the
round trip. Removing pmic@2 restores the exact original DTB. The script
compares an unmodified ramdisk replay before packaging the two removals.
The only changed file is bin/tb371fc-subsys/modules.load and the only
removed file is bin/tb371fc-subsys/tb371fc_pmic2_pd.ko. The kernel,
init, fstab, vendor and early UFS path are unchanged.

## M1 static01 on a computer USB port

- Exact boot readback 7211dae63149ade9271575734043c5f294eb93188b48d006f6f3d16d3b6d7191 (64,135,168 bytes).
- 146 packaged 6.18 modules, 8,533 CRC comparisons, zero errors. Vendor
  and upper tree unchanged, no unlabeled entries in either.
- Boot 4e0821cb-3921-4e2d-85fb-44cdc5050e89, early mount 7 ms,
  completed and unlocked, automatic A-slot success. Type-C UFP, sink,
  default power, 8 battery labels. No dynamic PMIC loader in sysfs.
- Read the IIO device named c440000.spmi:pmic@2:adc@3100. Channel
  usb_in_v_16 reported 4,933,904 and 4,934,944 uV. ADC5 processed
  voltage already accounts for the divider. Channel 7 is a sense
  voltage. Do not report it as input current without conversion.
- Battery current at uptime 55.32 s was -209,000 uA with display off.
  The pump was offline and PPS was disabled in RAM after enumeration.
  PD/PPS behavior, unplug, and calibrated power have not been verified.
  Initial TCPM hard resets on this port also occurred on the parent boot.
- 41 sensors, Bluetooth ON, thermal ready, cpustatsd and traced running.
  The first scan missed the saved AP. Wake and a framework scan exposed
  it at 5745 MHz. The device associated without credential changes,
  acquired IPv4 and received 2/2 ping replies. Automatic initial scan
  reliability remains open.
