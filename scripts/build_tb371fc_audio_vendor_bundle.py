#!/usr/bin/env python3
"""Stage an immutable TB371FC audio vendor bundle after the release gate passes.

The input is a private *offline* staging tree and a SHA-256 manifest.
The resulting tar is for integration in the ROM builder, not directly flashable.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

from check_tb371fc_audio_release import check

def artifact(root, entry):
    text = entry["path"].lstrip("/")
    rel = PurePosixPath(text)
    if not rel.parts or ".." in rel.parts or ":" in text or "\\" in text:
        raise ValueError(f"unsafe bundle path: {text}")
    if rel.parts[0] != "vendor":
        raise ValueError("bundle entries must stay under vendor/")
    path = root.joinpath(*rel.parts).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("bundle source outside staging root")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError(f"asset changed while staging: {text}")
    return text, data

def tar_bytes(files):
    out = io.BytesIO()
    with tarfile.open(mode="w", fileobj=out, format=tarfile.USTAR_FORMAT) as tar:
        for name, blob in sorted(files.items()):
            entry = tarfile.TarInfo(name)
            entry.size = len(blob)
            entry.mode = 0o755 if name.startswith("vendor/bin/") else 0o644
            tar.addfile(entry, io.BytesIO(blob))
    return out.getvalue()

def build(root, m):
    root = Path(root).resolve(strict=True)
    result = check(root, m)
    init = m["init_files"]
    assets = m["assets"]
    if not init or not assets:
        raise ValueError("declare init and audio policy/mixer assets explicitly")
    bundle = {}
    for entry in [m["service"], m["hal"], *init, *assets]:
        path, data = artifact(root, entry)
        if path in bundle:
            raise ValueError(f"duplicate bundle path: {path}")
        bundle[path] = data
    if not any(k.startswith("vendor/etc/init/") and k.endswith(".rc") for k in bundle):
        raise ValueError("init service declaration missing")
    if not any(k.startswith("vendor/etc/") and "audio_policy" in k for k in bundle):
        raise ValueError("audio policy missing")
    if not any(k.startswith("vendor/etc/") and "mixer_paths" in k for k in bundle):
        raise ValueError("board mixer missing")
    for entry in init:
        _, data = artifact(root, entry)
        for line in data.splitlines():
            line = line.split(b"#", 1)[0].strip()
            if b"ctl.restart" in line or b"restart vendor.audio-hal" in line:
                raise ValueError("vendor bundle must not add runtime audio restart hooks")
    status = dict(result, kind="offline-vendor-source-bundle", flashable=False)
    return tar_bytes(bundle), status

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("staging", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    try:
        image, status = build(a.staging, json.loads(a.manifest.read_text(encoding="utf-8")))
        with a.output.open("xb") as out:
            out.write(image)
        print(json.dumps(dict(status, sha256=hashlib.sha256(image).hexdigest())))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        p.exit(1, f"TB371FC audio bundle blocked: {exc}\n")
