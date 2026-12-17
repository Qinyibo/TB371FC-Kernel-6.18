#!/usr/bin/env python3
"""Correlate TB371FC R2 USB events after capture, without talking to a device."""
import argparse
import datetime as dt
import json
import re
import statistics
from pathlib import Path

KSTAMP = re.compile(r'^\[\s*(\d+(?:\.\d+)?)\]\s+(.*)$')

def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]

def kernel_events(path):
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        m = KSTAMP.match(line)
        if not m:
            continue
        t, msg = float(m[1]), m[2]
        if "PM: suspend entry" in msg:
            yield t, "suspend"
        elif "PM: suspend exit" in msg:
            yield t, "resume"
        elif "/tb371fc-diag/UDC a600000.usb" in msg and "succeeded" in msg:
            yield t, "bind"
        elif "HS-PHY not in L2" in msg:
            yield t, "l2-message"
        elif "TB371FC_DIAG USB" in msg and "udc=configured" in msg and "adbd=running" in msg:
            yield t, "configured"

def assess(root):
    host = rows(root / "wired-windows-proof.jsonl")
    proof = rows(root / "wired-after-owner-auth.jsonl")
    valid = [r for r in proof if r.get("valid") and r.get("rc") == 0]
    if not valid:
        raise ValueError("no validated ADB samples")
    ids = {r["values"][3] for r in valid}
    if len(ids) != 1:
        raise ValueError("ADB samples span multiple boots")
    anchor = [dt.datetime.fromisoformat(r["utc"]).timestamp() - float(r["values"][4].split()[0]) for r in valid]
    boot = statistics.median(anchor)
    events = list(kernel_events(root / "r2-usb-pm-after-auth.log"))
    suspend = next(t for t, event in events if event == "suspend")
    states = [(float(r["t"]), (r.get("status") or r.get("error") or "").lower()) for r in host]
    lost = [(states[i-1][0], t) for i, (t, status) in enumerate(states)
            if i and "unauthoriz" in states[i-1][1] and "no devices found" in status]
    reentry_races = []
    for i, (resumed, event) in enumerate(events):
        if event != "resume":
            continue
        after = events[i+1:]
        rebound = next((t for t, e in after if e == "bind"), None)
        if rebound is None or rebound - resumed > 2:
            continue
        resleep = next((t for t, e in after if e == "suspend" and t < rebound), None)
        if resleep is not None:
            reentry_races.append({"resume_s": resumed, "resleep_s": resleep, "bind_s": rebound,
                                  "bind_after_resleep_ms": round((rebound-resleep)*1000, 1)})
    windows = []
    for i, (t, event) in enumerate(events):
        if event != "resume":
            continue
        window = {"resume_s": t, "awake_observed_ms": None,
                  "first_bind_observed_ms": None, "first_configured_observed_ms": None}
        for ts, following in events[i+1:]:
            elapsed_ms = round((ts-t)*1000, 1)
            if following == "suspend":
                window["awake_observed_ms"] = elapsed_ms
                break
            if following == "resume":
                break
            if following == "bind" and window["first_bind_observed_ms"] is None:
                window["first_bind_observed_ms"] = elapsed_ms
            if following == "configured" and window["first_configured_observed_ms"] is None:
                window["first_configured_observed_ms"] = elapsed_ms
        windows.append(window)
    return {
        "wake_windows": windows,
        "warning": "Host time vs device uptime is an estimate; Windows polls bracket state, not the exact event.",
        "validated_usb_root_samples": len(valid),
        "host_uptime_anchor_spread_ms": round((max(anchor)-min(anchor))*1000, 1),
        "first_suspend_kernel_s": suspend,
        "first_suspend_host_estimate_utc": dt.datetime.fromtimestamp(boot+suspend, dt.timezone.utc).isoformat(),
        "usb_loss_poll_window_minus_suspend_estimate_s": [[round(a-boot-suspend,2),round(b-boot-suspend,2)] for a,b in lost],
        "observed_resuspend_before_successful_bind": reentry_races,
    }

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capture", type=Path)
    args = p.parse_args()
    print(json.dumps(assess(args.capture), indent=2))

if __name__ == '__main__':
    main()
