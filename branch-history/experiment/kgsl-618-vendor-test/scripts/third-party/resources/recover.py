#!/usr/bin/env python3
"""Recover and verify TB371FC private build inputs. No device operations."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import struct
import tarfile
import tempfile

try:
    import zstandard
except ModuleNotFoundError:
    zstandard = None

ROOT = Path(__file__).resolve().parents[3]
DOCS = ROOT / "docs/resources"
LEGACY_SHA256 = "a9882802788bb789b42b4087d2984edb1240d2c36419082e26209112f70d3f39"
FIRMWARE = "firmware/qcom/sm8250"
VENDOR = "vendor-pack/tree"
ANDROID_LINKS = {
    f"{VENDOR}/bin/modprobe": "toolbox",
    **{
        f"{VENDOR}/firmware/wlan/qca_cld/{folder}wlan_mac.bin":
        "/mnt/vendor/persist/wlan_mac.bin"
        for folder in ("", "qca6390/", "qca6490/")
    },
}


def sha256(path):
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def safe_name(value):
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value:
        raise ValueError(f"Invalid relative path: {value!r}")
    return path.as_posix()


def expect_file(path, digest):
    if path.is_symlink() or not path.is_file() or sha256(path) != digest:
        raise ValueError(f"Missing or SHA-256 mismatch: {path}")


def read_hashes(path):
    entries = {}
    for line in path.read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        name = safe_name(name)
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError(f"Invalid digest in {path}: {name}")
        if name in entries:
            raise ValueError(f"Duplicate digest entry in {path}: {name}")
        entries[name] = digest
    return entries


def extract(archive, dest):
    if zstandard is None:
        raise ValueError("python-zstandard is required for resource archive extraction")
    owners = {}
    seen = set()
    # Defer symlinks until all regular entries have been written. Host writes
    # therefore never follow a symlink supplied by a resource archive.
    links = []
    with archive.open("rb") as stream, zstandard.ZstdDecompressor().stream_reader(stream) as decompressed:
        with tarfile.open(fileobj=decompressed, mode="r|") as tar:
            for info in tar:
                name = safe_name(info.name)
                if name == ".":
                    if not info.isdir():
                        raise ValueError("Archive root is not a directory")
                    continue
                if name in seen:
                    raise ValueError(f"Duplicate archive member: {name}")
                seen.add(name)
                path = dest / name
                owners[name] = (info.uid, info.gid, info.mode & 0o777)
                if info.isdir():
                    path.mkdir(parents=True, exist_ok=True)
                elif info.isreg():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with tar.extractfile(info) as source, path.open("xb") as output:
                        shutil.copyfileobj(source, output)
                elif info.issym() and ANDROID_LINKS.get(name) == info.linkname:
                    links.append((path, info.linkname))
                else:
                    raise ValueError(f"Unsupported archive member: {name}")
    for path, target in links:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(target)
    for name, (uid, gid, mode) in sorted(owners.items(), reverse=True):
        path = dest / name
        if os.geteuid() == 0:
            os.chown(path, uid, gid, follow_symlinks=False)
        if not path.is_symlink():
            path.chmod(mode)
    return owners


def verify_legacy(dest, owners):
    manifest = read_hashes(dest / "resource.sha256")
    manifest.pop("resource.sha256", None)
    files = {name for name in owners if not (dest / name).is_symlink() and (dest / name).is_file()}
    if files != set(manifest) | {"resource.sha256"}:
        raise ValueError(
            f"Legacy manifest coverage differs: missing={sorted(set(manifest) - files)}, "
            f"unlisted={sorted(files - set(manifest) - {'resource.sha256'})}"
        )
    for name, digest in manifest.items():
        expect_file(dest / name, digest)


def check_venus(directory):
    data = (directory / "venus.mdt").read_bytes()
    if data[:7] != b"\x7fELF\x01\x01\x01" or len(data) < 52:
        raise ValueError("Venus metadata is not little-endian ELF32")
    offset = struct.unpack_from("<I", data, 28)[0]
    size, count = struct.unpack_from("<HH", data, 42)
    if size != 32 or offset < 52 or offset + size * count > len(data):
        raise ValueError("Venus ELF program header table is truncated")
    segments = []
    for i in range(count):
        kind, start, _, _, file_size, mem_size, flags, _ = struct.unpack_from(
            "<8I", data, offset + size * i
        )
        if not file_size:
            continue
        name = f"venus.b{i:02d}"
        segment = directory / name
        if segment.is_symlink() or not segment.is_file() or segment.stat().st_size != file_size:
            raise ValueError(f"Venus split segment {name} must be {file_size} bytes")
        is_payload = kind == 1 and (flags & (7 << 24)) != (2 << 24)
        if is_payload and file_size > mem_size:
            raise ValueError(f"Venus payload {name} exceeds its memory segment")
        if is_payload and start + file_size > len(data):
            segments.append(name)
    expected_files = {f"venus.b{i:02d}" for i in range(2, 11)} | {"venus.b19"}
    if set(segments) != expected_files:
        raise ValueError(f"Unexpected Venus runtime segments: {segments}")
    # This Qualcomm split image places the ELF header and hash segment
    # consecutively in the .mdt consumed for authentication.
    if data != (directory / "venus.b00").read_bytes() + (directory / "venus.b01").read_bytes():
        raise ValueError("Venus MDT header/hash contents differ from b00 + b01")
    print(f"Venus: {len(segments)} loadable split segments plus header and hash verified")



def extract_stock_dtbo(work, origins):
    rollback = work / "inputs/recovery-a-full-rollback.img"
    template = work / "inputs/stock-dtbo.img"
    with rollback.open("rb") as source:
        header = source.read(1660)  # Android boot header v2
        if header[:8] != b"ANDROID!" or len(header) != 1660:
            raise ValueError("Invalid stock recovery boot header")
        if struct.unpack_from("<I", header, 40)[0] != 2:
            raise ValueError("Stock recovery must have an Android v2 boot header")
        size, offset = struct.unpack_from("<IQ", header, 1632)
        if size != 4299963 or offset + size > rollback.stat().st_size:
            raise ValueError("Unexpected stock recovery DTBO range")
        source.seek(offset)
        template.write_bytes(source.read(size))
    expect_file(template, "fddb6b6a128341c83679e5154520c0ba73cfd3728399acb8c92108c6d211bdf6")
    origins["inputs/stock-dtbo.img"] = "DTBO table extracted from legacy private archive"
    rollback.unlink()


def verify_firmware(work):
    for name, digest in read_hashes(DOCS / "embedded-firmware.sha256").items():
        expect_file(work / "firmware" / name, digest)
    for name, digest in read_hashes(DOCS / "board-firmware.sha256").items():
        expect_file(work / name, digest)
    for name, digest in read_hashes(DOCS / "wlan.sha256").items():
        expect_file(work / name, digest)
    check_venus(work / FIRMWARE)


def register(work, name, source, provenance, origins, executable=False):
    dest = work / name
    if dest.exists() or dest.is_symlink():
        raise ValueError(f"Recovery input would overwrite {name}")
    if source.is_symlink() or not source.is_file() or not source.stat().st_size:
        raise ValueError(f"Missing or empty recovery input: {source}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)
    dest.chmod(0o755 if executable else 0o644)
    origins[name] = provenance


def recover(args):
    expect_file(args.legacy, LEGACY_SHA256)
    if args.dest.exists():
        raise ValueError(f"Destination already exists: {args.dest}")
    args.dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".tb371fc-resources-", dir=args.dest.parent) as temp:
        work = Path(temp) / "work"
        work.mkdir(mode=0o700)
        owners = extract(args.legacy, work)
        verify_legacy(work, owners)
        (work / "resource.sha256").unlink()
        origins = {}
        extract_stock_dtbo(work, origins)
        excluded = set()
        for name in owners:
            if name.endswith((".ko", ".ko.gz", ".ko.xz", ".ko.zst")):
                (work / name).unlink()
                excluded.add(name)
        for name, digest in read_hashes(DOCS / "board-firmware.sha256").items():
            source = args.repo_firmware / name
            expect_file(source, digest)
            register(work, name, source, "repository firmware locked by board-firmware.sha256", origins)
        for name, digest in read_hashes(DOCS / "wlan.sha256").items():
            source = args.ramdisk / "lib/firmware" / name.removeprefix("wlan-fw/")
            expect_file(source, digest)
            register(work, name, source, "historical session-close boot ramdisk", origins)
        busybox = args.ramdisk / "bin/busybox"
        expect_file(busybox, "52151e7f322f926b64049cdaa1410dc3ea6485525e0624b05813791c219ae933")
        register(work, "sysroot/usr/bin/busybox", busybox, "historical session-close boot ramdisk", origins, True)
        if args.supplements:
            for entry in json.loads(args.supplements.read_text()):
                name = safe_name(entry["path"])
                if not name.startswith(("reference/", "abi/", "firmware/")):
                    raise ValueError(f"Supplement must be isolated from deployable inputs: {name}")
                source = args.supplements.parent / safe_name(entry["file"])
                expect_file(source, entry["sha256"])
                register(work, name, source, entry["source"], origins, entry.get("executable", False))
        verify_firmware(work)
        rows = []
        for path in sorted(work.rglob("*")):
            name = path.relative_to(work).as_posix()
            if path.is_symlink():
                rows.append({"path": name, "status": "已恢复", "source": "387 MB private archive",
                             "link": os.readlink(path)})
            elif path.is_file():
                rows.append({"path": name, "status": "已恢复",
                             "source": origins.get(name, "387 MB private archive"),
                             "sha256": sha256(path), "size": path.stat().st_size})
        report = {"files": rows, "excluded_kernel_modules": sorted(excluded)}
        (work / "resources.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        if args.bundle:
            with args.bundle.open("xb") as output:
                try:
                    with zstandard.ZstdCompressor(level=7).stream_writer(output, closefd=False) as compressed:
                        with tarfile.open(fileobj=compressed, mode="w|", dereference=False) as tar:
                            def preserve_owner(info):
                                info.uid, info.gid, _ = owners.get(safe_name(info.name), (0, 0, 0))
                                info.uname = info.gname = ""
                                return info

                            tar.add(work, arcname=".", filter=preserve_owner)
                except BaseException:
                    args.bundle.unlink()
                    raise
        work.rename(args.dest)
    print(f"Recovered {len(rows)} entries. Excluded {len(excluded)} old kernel modules.")


def verify_extracted(dest):
    report = json.loads((dest / "resources.json").read_text())
    expected = set()
    for entry in report["files"]:
        name = safe_name(entry["path"])
        if name in expected:
            raise ValueError(f"Duplicate resource: {name}")
        expected.add(name)
        path = dest / name
        if entry.get("link") is not None:
            if not path.is_symlink() or os.readlink(path) != entry["link"]:
                raise ValueError(f"Missing or mismatched symbolic link: {name}")
        else:
            expect_file(path, entry["sha256"])
            if path.stat().st_size != entry["size"]:
                raise ValueError(f"Mismatched size: {name}")
    actual = {p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_symlink() or p.is_file()}
    if actual != expected | {"resources.json"}:
        raise ValueError("Resource manifest does not cover all archive files")
    verify_firmware(dest)
    print(f"Verified {len(expected)} resource entries.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    recover_args = commands.add_parser("recover")
    recover_args.add_argument("legacy", type=Path)
    recover_args.add_argument("ramdisk", type=Path, help="extracted historical ramdisk directory")
    recover_args.add_argument("dest", type=Path)
    recover_args.add_argument("--repo-firmware", type=Path, default=ROOT / "private-blobs")
    recover_args.add_argument("--supplements", type=Path)
    recover_args.add_argument("--bundle", type=Path)
    restore_args = commands.add_parser("restore")
    restore_args.add_argument("bundle", type=Path)
    restore_args.add_argument("sha256")
    restore_args.add_argument("dest", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "recover":
            recover(args)
        else:
            expect_file(args.bundle, args.sha256)
            if args.dest.exists():
                raise ValueError(f"Destination already exists: {args.dest}")
            args.dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix=".tb371fc-restore-", dir=args.dest.parent) as temp:
                work = Path(temp) / "work"
                work.mkdir(mode=0o700)
                extract(args.bundle, work)
                verify_extracted(work)
                work.rename(args.dest)
    except (OSError, ValueError, tarfile.TarError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
