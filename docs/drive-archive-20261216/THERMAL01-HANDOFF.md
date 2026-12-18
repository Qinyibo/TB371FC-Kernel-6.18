# TB371FC M1 Thermal01 — 2026-12-13
Commit b08644024132eac5ccbb1261c18d5e67e695a2ed on exp/a17-qpr2-batch3.
Source and test notes: aosp17/device/lenovo/tb371fc/thermal/.
The HAL is read-only. It replaces QTI Thermal 2.0 executable and rc.
TWRP verified vendor_a 558559232 bytes 95fe73ba0b760c0c28838802835d71960699fd67dc3c49e2e083d3021c3e28ab7.
USB01 and Thermal01 regenerated with identical image digests.
Android booted from UFS, tracked at 25.89 s to ADB, early mount_all 4 ms,
slot A successful, 41 sensors, both USB and Thermal registered.
HAL Ready true. 26 zones, 26 sets of thresholds, 5 cooling devices.
Both callback lifecycle tests passed. No induced heat or throttling.
Open: physical USB flip, real threshold events, power/VBUS, enforcing.
Evidence under D:/capture/TB371FC-20261212-POWER-01/m1-svc-audit/thermal01-live
and music02/thermal01-services relative to the power directory.
Next: classify 23 restarting services (13 linker failures), preserve
thermal-engine and the four early mounts in the M2 vendor migration.
