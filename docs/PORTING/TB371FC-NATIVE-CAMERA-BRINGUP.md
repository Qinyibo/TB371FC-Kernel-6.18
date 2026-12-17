# TB371FC native Android camera: first bring-up checkpoint

Current validated audio baseline: standalone QS a470c4e, boot_a SHA-256
07adf92ecdb9034fd642c6ce5afa64cac2a171a29f91df5cb382c5d8ca6bc55a.
On this boot Aperture is installed, CameraService reports zero camera
devices, the vendor Camera Provider 2.4 is stopped, and no media/video
device node is present. The mainline CAMCC, CAMSS and both CCI nodes are
present but disabled. CAMCC, CCI and CAMSS are configured as modules.
This is not a camera-app install problem.

## Evidence and limits

- Reviewed the Grok offline-a16 tree (fbfcd30) and offline HAL/ACK,
  hardware-offline and round-one review branches. Found useful peripheral
  sequencing, but no finished TB371FC camera patch or native camera pass.
- The original TB371FC vendor tree contains AX6637 rear candidates
  OFILM S5K4H7 and QTECH GC08A3, and front candidates OFILM/TXD HI1339.
  These are shipped alternatives, not identification of this physical unit.
  No actual fitted-sensor label appeared in the current Android properties.
- Our original board DTB places rear on CCI0/bus 0 + CSIPHY0,
  reset GPIO93, 24 MHz MCLK GPIO94; front uses CCI1/bus 0 + CSIPHY1,
  reset GPIO92, 24 MHz MCLK GPIO95. The stock phandles resolve to shared
  PM8150A L5 I/O, rear PM8150 L13 analog + PM8150A L3 digital, and front
  PM8150A L4 analog + L2 digital. No voltage or GPIO values were modified.
- [Same-board camera port](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/docs/CAMERA_PORT.md)
  supplies an S5K4H7 driver and verified stock-derived modes; its other
  tablet reported S5K4H7 rear and HI1339 front. This does not prove our
  rear supplier. GC08A3 already has a driver in the ACK source.
- [Same-board power investigation](https://github.com/oproskyrin/TB371FC-6.12/blob/d157b92721fbeeab823f56a677b3593babf3afe6/docs/CAMERA_INVESTIGATION.md)
  documents a hard lock at the first CAM_CC access after recovery/kexec.
  Our direct boot differs but does not prove the power island is accessible.
  Do not use devmem or speculative MMIO reads, fixed dummy power rails,
  bulk I2C scanning, or generic bootloader/firmware changes.
- The rebuilt CAMCC/CCI/CAMSS and V4L2 packet contains twelve modules.
  578 imports matched exact running-kernel or packet-export CRCs, with
  zero differences. Previous cached CCI and CAMSS modules failed that
  comparison; do not load them. The rebuilt packet remains untested on-device.

## Isolated first stage

tools/camera/stage-tb371fc-camcc-dtb.py checks the boot hash and Android v2
layout and emits only a DTB. The candidate changes only CAMCC status;
CAMSS/CCI/sensors stay disabled. Tested against the QS Android baseline;
candidate SHA-256:
e68d9d48b2c3cd47d985492956fcc995328684755f83acc4278701be0f319cce.
Wrong boot hash fails without creating an output file. No boot partition,
camera register, VINTF declaration, or Android audio runtime was changed.

Before deploying, reproduce and validate the QS restore path, preserve
stock rescue and capture early console on a direct boot, then qualify
CAMCC in isolation. If the power domain is proven, enable one controller
and do an ID-only rear probe in a separate build before streaming. Select
a real sensor by same-unit evidence; do not enable both candidates, the
actuator or the flash. First streaming evidence must be real RAW10 frames
from the sensor. After the raw graph works, connect an Android camera
provider/Camera2 path with actual preview and JPEG delivery. Do not
substitute a USB, virtual or test-pattern camera for the native cameras.

Acceptance: stock Android camera application can use the two physical
cameras, switch front/rear, preview real frames, and save decodable photos.
Video, low-light behavior, autofocus, flash and suspend/resume have
separate hardware gates and are not implied by the first photo.

## Offline build packet (not flashed)

The first CAMCC-only boot candidate was packed and read back on the host:
8d9327d9c1b8aa71d9aa83450794d3389b53d9afbd1931a5ee5d0a310e4d6fe8.
Its kernel, ramdisk and audio payload are byte-identical to the accepted
QS boot. CCI, CAMSS, sensors and flash are not enabled. The camera clock
module is not added to boot autoload; qualifying clock binding still
requires a controlled hardware session and recovery path.

Both rear sensor drivers compiled independently against the rebuilt media
packet: GC08A3 (61 verified symbol imports), S5K4H7 (59). Neither was
loaded. Front HI1339 lacks a verified 6.18 driver here.

tools/audio/qs/restore-approved-qs-media.ps1 checks the accepted QS boot,
HAL and module hashes before optionally restoring the audio route. Its
default mode is read-only and returned QS_AUDIO_ROUTE_ALREADY_READY on
the current tablet. This does not make module loading persistent.

The mainline camera-clock probe configures PLL registers immediately
after mapping. Compare the original [Kona driver](https://github.com/smith-dog/kernel-tb371fc/blob/main/drivers/clk/qcom/camcc-kona.c)
(clock, regulator and interconnect prerequisites) before any live test.
Do not assume upstream settings or the stock recovery state prove that
MMIO is safe. For the eventual Android integration, the
[Elish HAL](https://github.com/Lw5959/xiaomi-elish-linux-6.18/blob/4197f3f5f66ba486a5c8b65913c65fd582dddd01/src/elish618_camera_hal.cpp)
is a distinct reference for real RAW10 to Camera HAL3; its sensors,
buffer handle and ISP tuning are not interchangeable with TB371FC.
