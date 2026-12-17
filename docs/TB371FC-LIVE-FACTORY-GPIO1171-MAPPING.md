# Same-unit live factory GPIO map

The two existing Recovery partitions were both verified as `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`. Booting the existing Recovery via Fastboot's reboot-recovery command did not flash anything, change slots, or mount userdata for collection. Its ADB serial matched the test unit, and its kernel reported `4.19.157-perf+`. Its live chip list was:

| Controller | Base | Count |
| --- | ---: | ---: |
| PM8150L GPIO | 1076 | 9 |
| PM8150B GPIO | 1085 | 9 |
| PM8150 GPIO | 1094 | 6 |
| `f000000.pinctrl` | 1100 | 180 |

Thus global 1171 resolves to Kona TLMM offset 71 on the actual tablet in its existing factory-kernel Recovery, independent of the binary-derived hypothesis. The GPIO71 register location in the archived vendor binary and the active 6.18 SM8250 driver is the same SOUTH bank physical window starting at `0x0f547000`. Recovery was not an Android production audio boot and did not emit a TFA runtime file-selection log. Prior raw reads of this physical input in 6.18 were high, corresponding to QS in the stock selector's non-fallback branch. We do not claim direct stock driver selection or hardware playback from Recovery alone.

Returned normally to `abd30bdfc5e11df2f872e1807448e590fa388b9bc1936c82f59a7a734a8e4241` without writing boot_a; `test_be_s32=Y`; browser loop verified and hardware pointer 217440 → 315360 over the next sample. All physical channels remain disabled at this milestone.
