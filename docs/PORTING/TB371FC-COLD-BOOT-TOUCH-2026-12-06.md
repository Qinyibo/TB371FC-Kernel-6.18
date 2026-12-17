# TB371FC cold-boot touch regression (2026-12-06)

## Observed on the four-speaker baseline

After returning from the rear-camera RAW10 test to the verified QS Android
boot_a baseline, the owner could not operate the tablet by touch. Android
reported sys.boot_completed=1, uptime advanced, ADB and dumpsys responded,
and the launcher was focused with the display awake. This was not a whole-device
hang.

- Android registered NVTCapacitiveTouchScreen on /dev/input/event3 and input
  dispatch was enabled and not frozen.
- During a swipe check, event3 reported zero events. The NVT-ts-spi interrupt
  on GPIO68 (Linux IRQ 222 on that boot) stayed at zero. The boot log had
  already reported a successful firmware load and panel touch ready.
- A single screen sleep/wake cycle restored touch without a reboot, reflash,
  or driver rebind. The IRQ count then rose to 202 on CPU0. The owner confirmed
  touch worked again.

## Status and follow-up

Workaround verified: sleep the screen once, then wake it. The cold-boot
failure remains open; neither the camera test nor a specific cause has
been established. For the next deliberately scheduled cold boot, compare
first physical touch, IRQ 222 (or the current NVT-ts-spi IRQ), /dev/input
events, and panel/Novatek ordering before and after sleep/wake. Use the
existing panel-enable work at commit 6dc3453 as a comparison, and don't
mark resolved until touch works without the extra sleep/wake cycle.
