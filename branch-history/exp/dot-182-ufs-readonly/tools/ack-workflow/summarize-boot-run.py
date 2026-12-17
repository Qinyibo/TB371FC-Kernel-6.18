#!/usr/bin/env python3
"""Summarize a TB371FC capture without printing Android, network or USB identifiers."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re


MARKERS = {
    "usb_system_start": "USB RAM phase=before-system.raw",
    "usb_system_disconnect": "block nbd0: NBD_DISCONNECT",
    "usb_system_stream_verified": "USB system stream SHA-256 verified",
    "usb_system_verified": "USB RAM phase=verified-system.raw",
    "usb_data_start": "USB RAM phase=before-data.gz.nbd",
    "usb_data_disconnect": "block nbd2: NBD_DISCONNECT",
    "usb_data_transfer_verified": "USB RAM phase=verified-data.gz.nbd",
    "usb_data_ready": "USB RAM phase=data-ready",
    "cdc_restored": "TB371FC_NATIVE_NCM_OFF CDC ACM re-enumerated",
    "data_start": "TB371FC_NATIVE_SD decompressing data",
    "data_hash_start": "TB371FC_NATIVE_SD health phase=hashing-data",
    "data_verified": "/tb371fc-images/data.raw: OK",
    "vendor_sample": "NBD read-only sample OK nbd1",
    "vendor_disconnect": "block nbd1: NBD_DISCONNECT",
    "vendor_verified": "/tb371fc-images/vendor.raw: OK",
    "android_exec": "TB371FC_ANDROID_FIRSTSTAGE_EXEC",
    "dsi_probe_release": "TB371FC: releasing delayed DSI probe",
    "dsi_ready_before_android": "Android DRM before first stage connector=",
    "first_panel_off": "[NVT-ts-spi] nvt_panel_disabling",
    "suspend_entry": "PM: suspend entry",
    "suspend_exit": "PM: suspend exit",
    "return_deadline": "TB371FC_ANDROID_RETURN reason=deadline",
}
KERNEL_TIMESTAMP = re.compile(r"^\[\s*(\d+\.\d+)\]")
KMSG_TIMESTAMP = re.compile(r"^\d+,\d+,(\d+),[^;]*;")


def read_jsonl(path):
    if path.exists():
        with path.open(encoding="utf-8") as stream:
            for row in stream:
                if row.strip():
                    yield json.loads(row)


def uptime_markers(capture):
    markers = {}
    for file in ("console-cdc.txt", "kernel-kmsg.txt"):
        path = capture / file
        if not path.exists():
            continue
        with path.open(encoding="utf-8", errors="replace") as stream:
            for line in stream:
                stamp = KERNEL_TIMESTAMP.match(line)
                if stamp:
                    uptime = float(stamp[1])
                else:
                    stamp = KMSG_TIMESTAMP.match(line)
                    if not stamp:
                        continue
                    uptime = int(stamp[1]) / 1_000_000
                for name, marker in MARKERS.items():
                    if name not in markers and marker in line:
                        markers[name] = uptime
    return markers


def elapsed(event, start):
    if event is None or start is None:
        return None
    return round((datetime.fromisoformat(event["utc"]) - start).total_seconds(), 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="captured console and collector files")
    parser.add_argument("--reboot-log", type=Path,
                        help="original host reboot log whose file mtime marks the reboot request")
    args = parser.parse_args()
    if not (args.capture / "events.jsonl").is_file():
        parser.error("capture must contain events.jsonl")
    reboot_log = args.reboot_log or args.capture.with_name(
        args.capture.name + "-aux") / "reboot-recovery.log"
    start = (datetime.fromtimestamp(reboot_log.stat().st_mtime, timezone.utc)
             if reboot_log.is_file() else None)

    adb = complete = None
    for snapshot in read_jsonl(args.capture / "snapshots.jsonl"):
        parsed = snapshot.get("parsed") or {}
        if snapshot.get("exit_code") != 0 or not parsed.get("uptime"):
            continue
        if adb is None:
            adb = snapshot
        if parsed.get("sys.boot_completed") == "1":
            complete = snapshot
            break

    fastboot_return = r108_ready = r108_trigger = None
    last_state = None
    for event in read_jsonl(args.capture / "events.jsonl"):
        kind = event["event"]
        if kind in ("usb_present", "usb_absent"):
            last_state = kind
        if kind == "handshake_marker_seen" and event.get("marker") == "ready" and r108_ready is None:
            r108_ready = event
        if kind == "handshake_sent" and r108_trigger is None:
            r108_trigger = event
        if kind == "usb_class_changed" and event.get("present") and event.get("usb_class") == "fastboot":
            if start is not None and datetime.fromisoformat(event["utc"]) > start:
                fastboot_return = event

    markers = uptime_markers(args.capture)
    spans = {}
    for label, begin, end in (
        ("usb_system_transfer", "usb_system_start", "usb_system_disconnect"),
        ("usb_system_hash_after_disconnect", "usb_system_disconnect", "usb_system_verified"),
        ("usb_data_transfer", "usb_data_start", "usb_data_disconnect"),
        ("usb_data_expand_and_verify", "usb_data_transfer_verified", "usb_data_ready"),
        ("data_prepare", "data_start", "data_verified"),
        ("data_hash", "data_hash_start", "data_verified"),
        ("vendor_transfer_after_sample", "vendor_sample", "vendor_disconnect"),
        ("vendor_hash_after_disconnect", "vendor_disconnect", "vendor_verified"),
    ):
        if begin in markers and end in markers:
            spans[label] = round(markers[end] - markers[begin], 2)

    print(json.dumps({
        "host_seconds_after_reboot": {
            "r108_ready": elapsed(r108_ready, start),
            "r108_trigger": elapsed(r108_trigger, start),
            "authenticated_adb": elapsed(adb, start),
            "boot_completed": elapsed(complete, start),
            "fastboot_return": elapsed(fastboot_return, start),
        },
        "boot_completed_uptime": (float(complete["parsed"]["uptime"])
                                  if complete is not None else None),
        "kernel_uptime_markers": markers,
        "stage_seconds": spans,
        "last_usb_observation": last_state,
    }, indent=2))


if __name__ == "__main__":
    main()
