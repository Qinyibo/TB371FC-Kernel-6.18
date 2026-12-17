#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Create a separate checkvintf input excluding only C208's old supplicant fragment."""
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import xml.etree.ElementTree as ET

from audit_c208 import registries


OLD = Path("vendor/etc/vintf/manifest/manifest.xml")
DIGEST = "44eb838887d1bb904a0270bb80592691e0dcb01cea920012e681eb62bfb55b47"
AIDL = (
    ("android.hardware.wifi-service.xml", "android.hardware.wifi", "IWifi/default"),
    ("android.hardware.wifi.supplicant.xml", "android.hardware.wifi.supplicant", "ISupplicant/default"),
)


def stage(meta, capture, output):
    if (not (meta / "apex/apex-info-list.xml").is_file() or output.is_relative_to(meta)
            or any(p.is_symlink() for p in meta.rglob("*"))):
        raise ValueError("expected separate extracted VINTF inputs and output")
    if sha256((meta / OLD).read_bytes()).hexdigest() != DIGEST:
        raise ValueError("C208 supplicant fragment changed")
    services, live = registries(capture)
    if any(key.startswith(("android.hardware.wifi.supplicant@", "vendor.qti.hardware.wifi.supplicant@"))
           for key in live):
        raise ValueError("HIDL supplicant observed")
    for file, package, instance in AIDL:
        doc = ET.parse(meta / OLD.parent / file)
        matches = [(h.findtext("name"), h.findtext("fqname"))
                   for h in doc.findall("hal[@format='aidl']")]
        if matches != [(package, instance)] or services.count(package + "." + instance) != 1:
            raise ValueError(("missing unique AIDL replacement", instance))

    # Only stage the metadata, never edit a live partition or an input image.
    if any((meta / part / "bin").exists() for part in ("vendor", "system")):
        raise ValueError("use extracted metadata only")
    output.mkdir()
    for part in ("system", "system_ext", "vendor", "product", "odm", "apex"):
        shutil.copytree(meta / part, output / part)
    (output / OLD).unlink()


if __name__ == "__main__":
    stage(*(Path(x).resolve() for x in sys.argv[1:]))
