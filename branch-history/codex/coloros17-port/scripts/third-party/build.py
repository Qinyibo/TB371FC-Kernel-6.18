#!/usr/bin/env python3
"""Single entry for reproducible TB371FC bottom-layer preparation and audits."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def command(*args):
    subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True)


def manifest(directory):
    directory = Path(directory).resolve()
    files = []
    for path in sorted(p for p in directory.rglob("*") if p.is_file()):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        files.append({"path": path.relative_to(directory).as_posix(), "sha256": digest, "size": path.stat().st_size})
    output = directory / "BUILD.json"
    output.write_text(json.dumps({"status": "BUILD_ONLY", "files": files}, indent=2) + "\n")
    (directory / "SHA256SUMS").write_text("".join(f"{item['sha256']}  {item['path']}\n" for item in files))
    print(f"wrote {output} with {len(files)} files")


parser = argparse.ArgumentParser(description=__doc__)
sub = parser.add_subparsers(dest="command", required=True)
sub.add_parser("audit", help="validate patch metadata and Python entry points")
manifest_parser = sub.add_parser("manifest")
manifest_parser.add_argument("directory")
kernel_parser = sub.add_parser("kernel")
kernel_parser.add_argument("args", nargs=argparse.REMAINDER)
args = parser.parse_args()

if args.command == "audit":
    command("python3", ROOT / "scripts/third-party/apply-patches.py", "check")
    command("python3", "-m", "py_compile", ROOT / "scripts/third-party/kernel.py",
            ROOT / "scripts/third-party/apply-patches.py",
            ROOT / "scripts/third-party/resources/recover.py")
    print("third-party audit passed")
elif args.command == "manifest":
    manifest(args.directory)
else:
    command("python3", ROOT / "scripts/third-party/kernel.py", *args.args)
