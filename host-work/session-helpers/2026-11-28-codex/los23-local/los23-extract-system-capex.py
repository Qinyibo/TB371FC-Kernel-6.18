"""Extract the signed original APEX files that ship in the system CAPEX files."""

import argparse
import hashlib
import re
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile


def debugfs(image, request):
    return subprocess.check_output(["debugfs", "-R", request, str(image)], text=True)


def package_id(bundle):
    # The LineageOS 23 ApexManifest schema stores name in field 1 and version in field 2.
    output = subprocess.check_output(
        ["protoc", "--decode_raw"], input=bundle.read("apex_manifest.pb")
    ).decode()
    name = re.search(r'^1: "([A-Za-z0-9_.]+)"$', output, re.MULTILINE)
    version = re.search(r"^2: ([1-9][0-9]*)$", output, re.MULTILINE)
    if not name or not version:
        raise ValueError("Missing name or version in APEX manifest")
    return f"{name[1]}@{version[1]}"


def checksum(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def extract(image):
    listing = debugfs(image, "ls -p /system/apex")
    sources = re.findall(r"^/\d+/\d+/\d+/\d+/([A-Za-z0-9_.-]+\.capex)/\d+/$",
                         listing, re.MULTILINE)
    if "com.android.wifi.capex" not in sources or "com.android.adbd.capex" not in sources:
        raise ValueError("Expected Wi-Fi and adbd CAPEX files in this system image")
    cache_paths = []
    space_used = 0
    for name in sorted(sources):
        capex = Path(name)
        debugfs(image, f"dump /system/apex/{name} {capex}")
        with ZipFile(capex) as outer:
            package = package_id(outer)
            file = outer.getinfo("original_apex")
            if not 0 < file.file_size <= 160 * 1024 * 1024:
                raise ValueError(f"Unexpected original_apex size for {name}")
            space_used += file.file_size
            if space_used > 1024 * 1024 * 1024:
                raise ValueError("CAPEX inputs exceed the 1 GiB diagnostic cache budget")
            path = Path(f"{package}.decompressed.apex")
            with outer.open(file) as source, path.open("xb") as destination:
                shutil.copyfileobj(source, destination)
            with ZipFile(path) as original:
                if (package_id(original) != package
                        or original.read("apex_pubkey") != outer.read("apex_pubkey")):
                    raise ValueError(f"CAPEX metadata differs from signed APEX for {name}")
                original.getinfo("apex_payload.img")
        cache_paths.append(path)
        print(f"{checksum(path)}  {path}")
    return cache_paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("system_image", type=Path)
    args = parser.parse_args()
    paths = extract(args.system_image)
    Path("cache-files").write_text("".join(f"{path}\n" for path in paths))


if __name__ == "__main__":
    main()
