# test-094 — qcom_wdt driver clamp to 20 s

## Variable

`qcom_wdt_set_timeout()` clamps any requested timeout above 20 s down to 20 s, so
the value `watchdogd` requests (interval 10 + margin 20 = 30) cannot undo it.
`qcom_wdt_start()` is untouched, feeding continues normally.

Patch: `patches/platform/test-094-qcom-wdt-clamp-timeout-20.patch`
DTB: standard `c01aa705…` lineage (`timeout-sec` not used).

## On-device result

```
11:01:38  identity=qcom_wdt state=active timeout=20 pretimeout=1 max=32 min=1
11:01:38 → 11:02:10  every sample still 20
pings_ok: 81.409950 / 91.410037 / 101.410124 / 111.410232   (10 s cadence, max age 9.7 s)
```

The clamp holds for the whole Android runtime and feeding stays healthy.

## What the two rounds together showed

| round | timeout | last beacon | last ping | USB gone (uptime) | gap |
|---|---|---|---|---|---|
| 093 | 30 s | 125.37 | 117.49 | ≈184 | ≈59 s |
| 094 | 20 s | 118.26 | 111.41 | ≈138 | ≈20 s |

094: 118.26 + 20 ≈ 138 — the bite lands `timeout` seconds after the last beacon.
093 fits the same model if the freeze happened around 154 s.

Conclusion adopted at the time: the reset is *freeze first, watchdog bite later*;
the varying part is when the system freezes (118 s vs 154 s), not the watchdog.
That conclusion was later superseded by the ACK display work — see
`test-097-104-display-bisect`.

## Artifacts

| item | sha256 |
|---|---|
| recovery | `1035636e34fac52662bb5b7b808b69d846514cf8491ddcdbe523b5c60fd83c3c` |
| Image (48087? B) | `b735e5d7a27ef6d0df12a758a01437f117e0729984bd7526bfeca8c3dfa60d1b` |
| board.dtb | `630e24f367e2e526dcf1637eedfbbc6024d0246d45a3db7db44caaa4fe0e20e9` |
