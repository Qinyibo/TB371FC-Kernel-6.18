# R2 offline USB suspend analysis

The owner reports that the tablet display and touch resume normally. This
does not by itself establish USB reconnect, and the remote operator did not
have a synchronized, continuous view of the screen. No new ADB authorization,
USB replug, or reboot is inferred from the passive Windows samples.

## Reproduced correlation

Run correlate-usb-suspend.py on the local capture directory. It independently
checks for one boot identity and computes Windows time minus device uptime from
the seven successful USB-only samples. Anchor spread: 40.3 ms. Kernel first
system suspend = 42.573 s, mapped host estimate 05:02:25.142 UTC. The last
unauthorized host poll and first no-device poll bracket that estimate by
[-1.25 s, +1.79 s]. This is correlation at the polling resolution, not a
sub-millisecond measurement of host unplug. The simultaneous loss of the two
interfaces later is independent Windows PnP evidence.

The exact 6.18.65 build source has device system suspend call gadget suspend,
with a soft disconnect, IRQ sync and core exit. The Qualcomm glue disables
clock/interconnect after reporting the L2 bit; only host mode arms its wake
IRQs on this path. The L2 message is therefore not proof of PHY damage, and
suppressing it would not repair USB. See
https://lkml.iu.edu/2609.3/10250.html. The generic downstream Qualcomm path is
not equivalent to this ACK driver. Board-specific stock wake parity still
requires a matched trace.

One short wake re-entered sleep after ~265 ms; successful R2 UDC write
completed 23.7 ms after that new suspend-entry marker. Four later suspend
exits were followed by successful UDC bind in ~0.22–0.25 s. Bind success
alone is not proof of host enumeration or authorized ADB. The R2 init action
is driven by FunctionFS readiness and has no explicit PM resume deadline.
The configfs attempt to unbind an already detached gadget can return ENODEV;
in the observed boot and wake the next bind succeeded, so those errors alone
do not explain the loss.

A separate source-level observability gap: the device-mode core discards the
return from dwc3_gadget_resume. The attached opt-in diagnostic patch records
a nonzero result without changing reconnect policy, authorization, or PM
return values. Apply only to a diagnostic candidate; it is not a fix.
Next trace should distinguish core resume error, successful controller resume
but no Windows same-port enumeration, and successful enumeration with only
ADB authentication pending. Separately measure plugged idle and unplugged idle
before considering any board-scoped suspend policy.

## Second offline pass: six individual wake windows

`correlate-usb-suspend.py` now separates successful writes to the UDC
configuration file from an actually configured bus, and never credits an
event after the next suspend entry to the preceding wake. Regression checks
on the original logs reproduced the following:

| Resume at kernel seconds | Next sleep after | Bind in same window | First configured sample |
|---:|---:|---:|---:|
| 632.901656 | 265.0 ms | none; bind logged 23.7 ms after next suspend entry | not observed |
| 633.196886 | 801.5 ms | none newly logged | not observed |
| 3672.253806 | 12.483 s | 242.3 ms | 1,809.9 ms |
| 3718.420447 | 16.520 s | 227.3 ms | 842.0 ms |
| 3736.064547 | 12.592 s | 215.2 ms | 2,039.3 ms |
| 3752.372987 | no next entry in excerpt | 250.9 ms | 890.9 ms |

These are first samples, not exact enumeration latency. Absence of a
configured sample in a sub-second interval is not proof that no brief host
enumeration occurred. The two short wake windows and four observed recovery
windows support a timing explanation, not a universal fixed timing
threshold. In all four configured windows the hardware path came back
on the same boot; that rules out a permanent controller failure in this
capture, not intermittent hardware faults. Windows stored no matching
historical USB/PnP event that can classify the short windows in more detail.
The most useful remaining discriminator is a synchronized host arrival
trace while the device remains awake.

In this exact build, gadget soft-connect first invokes a DWC3 core reset,
then starts the gadget and waits for run/stop synchronization; either reset
or run/stop can return a failure hidden by the caller. The saved logs
cannot say that either failure actually happened in the short windows.
The diagnostic patch compiled as an isolated ARM64 object with original
Android Clang 22.0.2 r596125 and the cached kernel flags; existing core
source and object hashes were unchanged. Diagnostic object SHA-256:
fa9e410299ef991168b1412f4c7d820da60a48b42ff96d438843edc76b416585.
No image was linked or installed.
