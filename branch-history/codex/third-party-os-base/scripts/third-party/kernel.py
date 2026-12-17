#!/usr/bin/env python3
"""Prepare and verify the TB371FC kernel source from a pinned Git commit."""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tb371fc"
SERIES = json.loads((BOARD / "series.json").read_text())
DTS = "arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc-"


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def git(tree, *args):
    return subprocess.check_output(["git", "-C", tree, *args], text=True).strip()


def apply_series(tree):
    entries = SERIES["patches"]
    ids = {entry["id"] for entry in entries}
    if len(ids) != len(entries):
        raise ValueError("Duplicate patch ID")
    applied = set()
    touched = set()
    for entry in entries:
        if not entry["default"]:
            continue
        ident = entry["id"]
        patch = BOARD / "patches" / entry["file"]
        if set(entry["depends_on"]) - applied:
            raise ValueError(f"{ident}: missing or out-of-order dependency")
        if set(entry["conflicts"]) & applied or any(
            ident in other["conflicts"] for other in entries if other["id"] in applied
        ):
            raise ValueError(f"{ident}: patch conflict")
        patch_paths = {
            row.split("\t", 2)[2] for row in git(tree, "apply", "--numstat", patch).splitlines()
        }
        if patch_paths != set(entry["paths"]) or touched & patch_paths:
            raise ValueError(f"{ident}: unexpected paths or duplicate source ownership")
        run("git", "-C", tree, "apply", "--check", "--index", patch)
        run("git", "-C", tree, "apply", "--index", "--whitespace=nowarn", patch)
        applied.add(ident)
        touched.update(patch_paths)

    result = git(tree, "write-tree")
    if result != SERIES["release_tree"]:
        raise ValueError(f"Resulting kernel tree differs from the reviewed snapshot: {result}")
    print(f"Verified patched tree {result}", flush=True)


def fetch(destination):
    destination = destination.resolve()
    if destination.exists():
        raise ValueError(f"Source destination exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".ack-", dir=destination.parent) as staging:
        tree = Path(staging) / "src"
        tree.mkdir()
        probe = tree / ".case-sensitive"
        probe.touch()
        if (tree / ".CASE-SENSITIVE").exists():
            raise ValueError("The kernel checkout requires a case-sensitive filesystem")
        probe.unlink()
        run("git", "init", "-q", tree)
        run("git", "-C", tree, "fetch", "--depth=1", SERIES["upstream_url"], SERIES["upstream"])
        run("git", "-C", tree, "checkout", "--quiet", "--detach", "FETCH_HEAD")
        if git(tree, "rev-parse", "HEAD") != SERIES["upstream"]:
            raise ValueError("Upstream commit mismatch")
        apply_series(tree)
        tree.rename(destination)


def check_source(tree):
    if (git(tree, "rev-parse", "HEAD") != SERIES["upstream"]
            or git(tree, "write-tree") != SERIES["release_tree"]
            or git(tree, "diff", "--name-only")
            or git(tree, "ls-files", "--others")):
        raise ValueError("Kernel source must be an unmodified output of the prepare stage")


def build(tree, output, clang_bin, firmware, jobs):
    import os
    import platform

    if platform.system() != "Linux":
        raise ValueError("Kernel build requires a Linux host")
    check_source(tree)
    manifest = ROOT / "docs/preview/embedded-firmware.sha256"
    run("sha256sum", "-c", manifest, cwd=firmware)
    env = dict(os.environ, PATH=f"{clang_bin}:{os.environ['PATH']}")
    clang_version = subprocess.check_output([clang_bin / "clang", "--version"], text=True)
    if "r596125" not in clang_version:
        raise ValueError("Expected the pinned clang-r596125 toolchain")
    output.mkdir(parents=True, exist_ok=False)
    make = ["make", "-C", tree, f"O={output}", "ARCH=arm64", "LLVM=1", "LLVM_IAS=1"]
    run(*make, "tb371fc_defconfig", env=env)
    run(tree / "scripts/config", "--file", output / ".config",
        "--set-str", "EXTRA_FIRMWARE_DIR", firmware)
    run(*make, "olddefconfig", env=env)
    required = ["SND_SOC_TFA98XX", "VIDEO_QCOM_VENUS", "VIDEO_TB371FC_HI1339",
                "VIDEO_TB371FC_S5K4H7", "INPUT_TB371FC_GOODIX_FP", "TB371FC_QSEECOM_COMPAT"]
    config = (output / ".config").read_text()
    for symbol in required:
        if not re.search(rf"^CONFIG_{symbol}=[my]$", config, re.MULTILINE):
            raise ValueError(f"Required hardware support missing after Kconfig resolution: {symbol}")
    run(*make, f"-j{jobs}", "Image", "modules",
        "qcom/sm8250-lenovo-tb371fc-ufs.dtb",
        "qcom/sm8250-lenovo-tb371fc-ordinary.dtbo", env=env)
    finalize(output, clang_bin)


def finalize(output, clang_bin):
    files = [".config", "Module.symvers", "arch/arm64/boot/Image",
             DTS + "ufs.dtb", DTS + "ordinary.dtbo"]
    files.extend(str(file.relative_to(output)) for file in sorted(output.rglob("*.ko")))
    with (output / "SHA256SUMS").open("w") as manifest_out:
        for name in files:
            with (output / name).open("rb") as artifact:
                digest_context = hashlib.sha256()
                for block in iter(lambda: artifact.read(1024 * 1024), b""):
                    digest_context.update(block)
                digest = digest_context.hexdigest()
            print(f"{digest}  {name}", file=manifest_out)
    (output / "BUILD.json").write_text(json.dumps({
        "upstream": SERIES["upstream"], "tree": SERIES["release_tree"],
        "toolchain": subprocess.check_output([clang_bin / "clang", "--version"], text=True),
        "verification": "BUILD_ONLY",
    }, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("prepare").add_argument("source", type=Path)
    sub.add_parser("check").add_argument("source", type=Path)
    compile_parser = sub.add_parser("build")
    for name in ("source", "output", "clang_bin", "firmware"):
        compile_parser.add_argument(name, type=Path)
    compile_parser.add_argument("--jobs", type=int, default=4)
    finalize_parser = sub.add_parser("finalize")
    finalize_parser.add_argument("output", type=Path)
    finalize_parser.add_argument("clang_bin", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            fetch(args.source)
        elif args.command == "check":
            check_source(args.source.resolve())
            print(f"Verified patched tree {SERIES['release_tree']}")
        elif args.command == "finalize":
            finalize(args.output.resolve(), args.clang_bin.resolve())
        else:
            if args.jobs < 1:
                raise ValueError("--jobs must be positive")
            build(*(getattr(args, name).resolve()
                    for name in ("source", "output", "clang_bin", "firmware")), args.jobs)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
