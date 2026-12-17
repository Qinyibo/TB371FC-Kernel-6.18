#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Correlate checkvintf's uncovered instances with a single Android boot."""
from collections import Counter, defaultdict
import csv
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


def declarations(root):
    packages = defaultdict(set)
    for f in sorted(root.rglob("*.xml")):
        doc = ET.parse(f).getroot()
        if doc.tag != "manifest" or doc.get("type") != "device":
            continue
        for hal in doc.findall("hal"):
            packages[hal.findtext("name")].add(str(f.relative_to(root)))
    return packages


def registries(snapshot):
    for key in ("start", "hidl", "binder", "init", "end"):
        if (snapshot / (key + ".stderr")).stat().st_size:
            raise ValueError(("capture warnings", key))
    start, end = [(snapshot/(key+".stdout")).read_text().splitlines()
                  for key in ("start", "end")]
    if (len(start) != 3 or len(end) != 3 or start[0] != end[0]
            or float(end[1].split()[0]) < float(start[1].split()[0])
            or start[2] != "1" or end[2] != "1"):
        raise ValueError("boot changed during capture")
    live = defaultdict(set)
    for line in (snapshot/"hidl.stdout").read_text().splitlines():
        parts = line.split()
        if parts and parts[-1] in {"alive", "registered;dead", "declared", "N/A"}:
            live[parts[0]].add(parts[-1])
    services = re.findall(r"^\d+\s+(\S+):\s+\[", (snapshot/"binder.stdout").read_text(), re.M)
    if not services or not live:
        raise ValueError("empty source")
    return services, live


def report(services, live):
    binder_packages = {x.split("/")[0].rsplit(".", 1)[0] for x in services
                       if x.startswith("android.hardware.") and "/" in x}
    hw_packages = {x.split("@")[0] for x, states in live.items()
                   if x.startswith("android.hardware.") and "alive" in states}
    print("Android hardware packages", len(binder_packages), "AIDL,", len(hw_packages),
          "HIDL, overlap", sorted(binder_packages & hw_packages))
    print("HIDL only", sorted(hw_packages - binder_packages))


def collect(log, metadata, snapshot):
    text = log.read_text()
    if not text.rstrip().endswith("INCOMPATIBLE"):
        raise ValueError("expected a completed incompatible checkvintf run")
    marker = "not specified in framework compatibility matrix:"
    if text.count(marker) != 1 or "Suggested fix:" not in text.split(marker)[1]:
        raise ValueError("missing or ambiguous mismatch list")
    instances = text.split(marker)[1].split("Suggested fix:")[0].strip().splitlines()
    services, live = registries(snapshot)
    report(services, live)
    packages = declarations(metadata/"vendor/etc/vintf")
    if not instances or len(instances) != len(set(instances)):
        raise ValueError("empty or duplicate instance")
    for raw in instances:
        key = raw.strip()
        if "::" in key:
            name = key.split("@", 1)[0]
            states = live.get(key, set())
            status = "live" if "alive" in states else ",".join(sorted(states)) or "not-observed"
            interface = "HIDL"
        else:
            fq = key.split(" ", 1)[0]
            name = fq.rsplit(".", 1)[0]
            status = "registered" if fq in services else "not-observed"
            interface = "AIDL"
        if not packages[name]:
            raise ValueError(("unmapped vendor declaration", key))
        yield interface, key, status, ",".join(sorted(packages[name]))


if __name__ == "__main__":
    log, meta, snapshot, output = map(Path, sys.argv[1:])
    rows = list(collect(log, meta, snapshot))
    with output.open("x") as stream:
        out = csv.writer(stream, delimiter="\t", lineterminator="\n")
        out.writerow(["interface", "instance", "observation", "package_xml"])
        out.writerows(rows)
    print("instances", len(rows), Counter((r[0], r[2]) for r in rows))
