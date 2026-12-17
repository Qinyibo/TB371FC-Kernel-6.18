# TB371FC: opt-in USB ADB while the screen is off

This test candidate changes power policy, not USB authentication or display
policy. The current 6.18 device-mode PM path drops the USB gadget on system
suspend. Keeping the display lit would hide the problem. Instead, this
candidate holds a kernel wakeup source only while a host has successfully
configured the wired FunctionFS ADB endpoints. The device can still blank
and lock its display.

## Scope

- Default off. A diagnostic kernel must explicitly enable the boot parameter
  `usb_f_fs.tb371fc_adb_keepawake=1`.
- Requires the archived board-compatible string `lenovo,tb371fc`, controller
  `a600000.usb`, and FunctionFS mount name `adb`. Host mode, charger-only
  devices and other USB functions do not acquire this wakeup source on their
  own. An initialized but unconfigured ADB function does not acquire it.
- Release on USB function disable/reset or unbind; only reacquire after a
  successful endpoint enable. When a host is configured, Android's USB
  key approval still works exactly as before. This policy does not inspect
  whether a host subsequently passes ADB authentication.
- The affected, configured USB debugging session intentionally blocks deep
  system suspend; CPU idle and display blanking are not overridden. Extra
  power use while connected is expected. This is not a USB hardware wake
  implementation for a system that has already entered deep sleep.
- No requirement to tweak Windows USB or switch ADB to TCP. Do not include
  the opt-in by default in general ROM packages.

## Offline verification

Applied and built in temporary storage with original Android Clang 22.0.2
r596125 and the cached FunctionFS flags from ACK source
c22205f6c5bc5c483d45ffd8d39340a505976a2a. Verified an AArch64 object and checked
that original source and existing object hashes remained unchanged.
Scratch object: 563,536 bytes, SHA-256
4787ab93e58c0f92307bd4916775b194d8ae7a3082327da168fc58cbd216ba52.
No kernel image linked, no boot image packaged, no device writes.

## Hardware acceptance before claiming a fix

On one board, use R2 as control and the candidate with the opt-in as treatment,
same PC/cable/port, no screen stay-on setting. After existing ADB authorization,
verify the screen is off, sleep counters and wakeup source state, and leave
the connection idle for at least 5 minutes before Windows initiates another
USB-only ADB request. Confirm the serial port is present and the boot ID did
not change. Repeat three times. Then unplug while the screen is off and verify
wakeup source deactivates and suspend counters advance; repeat with ADB disabled
and with a charge-only cable. Reject this candidate if unplug leaves it awake,
ADB authentication changes, or the screen remains on. Separately test whether
an attached host can wake the system from genuine suspend; this candidate
does not claim that capability.
