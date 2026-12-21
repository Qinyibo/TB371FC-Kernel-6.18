#!/usr/bin/env python3
"""Validate native-stage1/audio/audio_effects_config.xml integrity offline."""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

xml_path = Path(r"E:\TB371FC-Repair-1219\native-stage1\audio\audio_effects_config.xml")
raw = xml_path.read_bytes()
assert b"\r\n" not in raw, "CRLF line endings found; expected LF"

tree = ET.parse(xml_path)
root = tree.getroot()
ns = {"a": "http://schemas.android.com/audio/audio_effects_conf/v2_0"}
uuid_re = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")

libs = {}
for el in root.findall(".//a:libraries/a:library", ns):
    name = el.attrib["name"]
    assert name not in libs, f"Duplicate library '{name}'"
    libs[name] = el.attrib["path"]

effects = {}
for el in root.findall(".//a:effects/a:effect", ns):
    name = el.attrib["name"]
    lib = el.attrib["library"]
    uuid = el.attrib["uuid"]
    assert name not in effects, f"Duplicate effect '{name}'"
    assert lib in libs, f"Effect '{name}' references missing library '{lib}'"
    assert uuid_re.match(uuid), f"Invalid UUID format for '{name}': {uuid}"
    if "type" in el.attrib:
        assert uuid_re.match(el.attrib["type"]), f"Invalid type UUID for '{name}': {el.attrib['type']}"
    effects[name] = (lib, uuid)

preprocess_refs = []
for stream in root.findall(".//a:preprocess/a:stream", ns):
    stype = stream.attrib["type"]
    for app in stream.findall("a:apply", ns):
        ename = app.attrib["effect"]
        assert ename in effects, f"preprocess '{stype}' references missing effect '{ename}'"
        preprocess_refs.append((stype, ename))

device_effects = []
for dev in root.findall(".//a:deviceEffects/a:device", ns):
    dtype = dev.attrib["type"]
    for app in dev.findall("a:apply", ns):
        ename = app.attrib["effect"]
        assert ename in effects, f"deviceEffects '{dtype}' references missing effect '{ename}'"
        device_effects.append((dtype, ename, effects[ename][0], effects[ename][1]))

print(f"OK: {xml_path}")
print(f"  line endings: LF")
print(f"  libraries:    {len(libs)} (no duplicates)")
print(f"  effects:      {len(effects)} (no duplicates, all UUIDs valid)")
print(f"  preprocess:   {len(preprocess_refs)}")
print(f"  deviceEffects: {len(device_effects)}")
for row in device_effects:
    print(f"    - {row[0]} -> {row[1]} (lib={row[2]}, uuid={row[3]})")
sys.exit(0)
