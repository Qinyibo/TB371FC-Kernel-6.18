# TB371FC M1 power, USB host verification, 2026-12-12

The two pinned repacks have been replayed offline. Input trees and images stay
local. Use the prepared 6.18.65 build, clang r596125, the original host tools,
an ext4 scratch directory and the existing MM8013 module from the parent
README. The zero-context diffs apply to the pinned sources via patch -p6.
M1-base.diff reconstructs the existing board delta. Only 0002 changes Type-C
behavior relative to the booted M1 baseline.

From aosp17/kernel/power, with absolute input and scratch paths, run

    bash m1/build-tcpm.sh "$KERNEL_SRC" "$KERNEL_OUT" "$SCRATCH/tcpm"
    bash pack-m1-gauge.sh "$M1_BOOT" "$GAUGE_KO" "$SCRATCH/gauge"
    bash pack-m1-gauge.sh "$SCRATCH/gauge/boot-m1-mm8013.img" "$SCRATCH/tcpm/qcom_pmic_tcpm.ko" "$SCRATCH/pair"
    bash m1/pack-policy.sh "$M1_VENDOR" "$SCRATCH/policy"

The vendor step requires root for loop mounts and xattrs. The CIL is
derived from the board genfs_contexts. 3,213 entries, zero unlabeled, only
vendor_sepolicy.cil changed. The boot steps each replace a single module
among 271 entries. The output size is 61,394,944 bytes for boot and
554,713,088 for vendor. Readback SHA-256 in evidence/m1-readproof.txt
is in vendor, boot, CIL order after the two separate flashes.

## Device observations

- Vendor-only boot retained 0x1550=06 and gave 8/8 TCPM battery labels.
  Boot with both modules gave 07 and the same labels without chcon.
  sig-tx stayed at 2 from the initial sample to uptime 1464 s.
  The USB host sent no PD messages. No high-power claim.
- screen.csv captures 16 aligned MM8013, BatteryService and SystemUI reads.
  The display at backlight 50 drew more than the host supplied. With the
  display off the battery charged. All three levels progressed from 27 to 28.
  A transient mismatch during partition hashing is visible in m1-readproof.txt.
  See post-read-sync.csv for subsequent samples at five-second intervals.
- Android reached RUNNING_UNLOCKED. Both 90 s checks expired. A stale
  soc/1d84000.ufshc wait took 5010 ms. mount_all took 80029 ms skipping
  persist, modem_a, dsp_a and bluetooth_a in turn. Resolve only one owner
  for the read-only persist mount before changing the paths.
- SELinux is permissive. No battery sysfs denial was found in the saved
  early boot excerpt. Five Health denials involved bpf_progs_loaded_prop
  and fs_bpf. Baseline early logs were incomplete so regression status
  remains open. Thermal HAL was not ready.

## Charging hold

The shipped SMB1396 build ID was 35830c3f95127f3106ffca429de2f40d9a5d8f4f.
Its control loop consumes signed MM8013 current, negative during charging,
as if positive. The module also queries pm8150b-usb while the device only
exports pm8150b-usb-observed without voltage. The earlier STARTING check
admits a zero reading. See collaborator ab7d17e68 for the voltage gate.
Neither the negotiated setpoint nor the input limit is measured VBUS.
The pump was idle on the host. PPS was disabled via the live module enable
parameter for this boot only. Reboot restores the shipped default.
Do not treat these images as validated for high-power charging.
