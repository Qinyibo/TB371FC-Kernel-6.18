#!/usr/bin/env python3
"""Build the RAM-only AOSP SDK 36 software security HAL comparison vendor."""
import argparse
import gzip
import hashlib
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import tarfile
from xml.etree import ElementTree
from zipfile import ZipFile


VENDOR_SHA = "fc52e85c6259cc0e634a6f481a07e48daf459ca0abc9ca4ebfe913c60a57303f"
SDK_SHA = "9cbf19cdaddff880d3312a09f20518bbb2785cbcf942c5e236b13f468b3c085e"
SERVICE = "android.hardware.security.keymint-service"
GATEKEEPER = "com.android.hardware.gatekeeper.nonsecure.apex"
PRIVATE_LIB_DIR = "lib64/tb371fc-soft-security"
LEGACY_INIT = (
    "qseecomd.rc",
    "vendor.qti.hardware.qseecom@1.0-service.rc",
    "keymasterd.rc",
    "android.hardware.keymaster@4.1-service-qti.rc",
    "android.hardware.gatekeeper@1.0-service-qti.rc",
)
LEGACY_HALS = {
    "vendor.qti.hardware.qseecom",
    "android.hardware.keymaster",
    "android.hardware.gatekeeper",
}
SDK_LIBRARIES = (
    "android.hardware.security.keymint-V4-ndk.so",
    "android.hardware.security.rkp-V3-ndk.so",
    "android.hardware.security.secureclock-V1-ndk.so",
    "android.hardware.security.sharedsecret-V1-ndk.so",
    "lib_android_keymaster_keymint_utils.so",
    "libcppbor.so",
    "libcppcose_rkp.so",
    "libkeymaster_messages.so",
    "libkeymaster_portable.so",
    "libkeymint.so",
    "libpuresoftkeymasterdevice.so",
    "libsoft_attestation_cert.so",
)


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def extract(image, tree, xattrs, fsck, shim):
    tree.mkdir()
    subprocess.run([fsck, "--xattrs", f"--extract={tree}", image], check=True, env={
        **os.environ, "LD_PRELOAD": str(shim), "TB371FC_EROFS_XATTRS": str(xattrs),
    })
    labels = {}
    for line in xattrs.read_text().splitlines():
        filename, name, value = line.split("\t")
        relative = Path(filename).relative_to(tree).as_posix()
        labels.setdefault(relative, {})[name] = bytes.fromhex(value)
    if "security.selinux" not in labels.get("etc/selinux/vendor_sepolicy.cil", {}):
        raise RuntimeError("EROFS extraction missed SELinux xattrs")
    return labels


def install_sdk_file(sdk, source, tree, labels, context, destination=None, mode=0o644):
    relative = destination or source
    target = tree / relative
    if target.exists() or target.is_symlink():
        raise RuntimeError(f"Unexpected vendor path collision: {relative}")
    subprocess.run(["debugfs", "-R", f"dump /{source} {target}", sdk],
                   check=True, capture_output=True)
    if not target.is_file() or target.stat().st_size == 0:
        raise RuntimeError(f"SDK file missing: {source}")
    target.chmod(mode)
    labels[relative] = {"security.selinux": context.encode() + b"\0"}
    return target


def stage_vendor(sdk, tree, labels, sdk36_runtime=False):
    for filename in LEGACY_INIT:
        relative = f"etc/init/{filename}"
        (tree / relative).unlink()
        labels.pop(relative, None)

    vintf = tree / "etc/vintf"
    removed = set()
    for manifest in (vintf / "manifest.xml", *sorted((vintf / "manifest").glob("*.xml"))):
        document = ElementTree.parse(manifest)
        root = document.getroot()
        legacy = [hal for hal in root.findall("hal") if hal.findtext("name") in LEGACY_HALS]
        for hal in legacy:
            root.remove(hal)
            removed.add(hal.findtext("name"))
        if legacy:
            ElementTree.indent(document, space="    ")
            document.write(manifest, encoding="utf-8", xml_declaration=True)
    if removed != LEGACY_HALS:
        raise RuntimeError(f"Unexpected legacy HAL set: {sorted(removed)}")

    config_context = "u:object_r:vendor_configs_file:s0"
    vendor_context = "u:object_r:vendor_file:s0"
    apex_context = "u:object_r:vendor_apex_file:s0"
    service_context = "u:object_r:hal_keymint_default_exec:s0"
    if sdk36_runtime:
        service_context = "u:object_r:hal_keymaster_default_exec:s0"
        policy = (tree / "etc/selinux/vendor_sepolicy.cil").read_text()
        if "(type hal_keymaster_default_exec)" not in policy:
            raise RuntimeError("Vendor policy lacks the Keymaster executable type")
        contexts = tree / "etc/selinux/vendor_file_contexts"
        path = r"/vendor/bin/hw/android\.hardware\.security\.keymint-service"
        contexts.write_text(contexts.read_text().rstrip("\n") + f"\n{path}  {service_context}\n")
        services = tree / "etc/selinux/vendor_service_contexts"
        contents = services.read_text() if services.exists() else ""
        instance = "android.hardware.security.sharedsecret.ISharedSecret/gatekeeper"
        services.write_text(contents.rstrip("\n") + f"\n{instance}  u:object_r:hal_sharedsecret_service:s0\n")
        labels.setdefault("etc/selinux/vendor_service_contexts", labels["etc/selinux/vendor_file_contexts"].copy())
    service = install_sdk_file(sdk, f"bin/hw/{SERVICE}", tree, labels, service_context, mode=0o755)
    print(f"{digest(service)}  {service.name}")
    rc = install_sdk_file(sdk, f"etc/init/{SERVICE}.rc", tree, labels, config_context)
    with rc.open("a") as stream:
        stream.write(f"    setenv LD_LIBRARY_PATH /vendor/{PRIVATE_LIB_DIR}\n")
    for name in ("keymint", "secureclock", "sharedsecret"):
        fragment = install_sdk_file(sdk, f"etc/vintf/manifest/android.hardware.security.{name}-service.xml",
                                    tree, labels, config_context)
        ElementTree.parse(fragment)

    for relative, context in (("apex", apex_context), (PRIVATE_LIB_DIR, vendor_context)):
        directory = tree / relative
        if not directory.exists():
            directory.mkdir(mode=0o755)
            labels[relative] = {"security.selinux": context.encode() + b"\0"}
    if sdk36_runtime:
        labels["apex"]["security.selinux"] = apex_context.encode() + b"\0"
    apex = install_sdk_file(sdk, f"apex/{GATEKEEPER}", tree, labels, apex_context)
    with ZipFile(apex) as archive:
        if archive.testzip() or not {"apex_payload.img", "apex_pubkey"} <= set(archive.namelist()):
            raise RuntimeError("Invalid Gatekeeper APEX")
    print(f"{digest(apex)}  {apex.name}")
    libraries = SDK_LIBRARIES + (("libc++.so", "libcrypto.so") if sdk36_runtime else ())
    for library in libraries:
        install_sdk_file(sdk, f"lib64/{library}", tree, labels, vendor_context,
                         destination=f"{PRIVATE_LIB_DIR}/{library}")


def write_archive(tree, labels, path, changed=None):
    def attach_xattrs(member):
        relative = Path(member.name).as_posix()
        if changed is not None and relative == ".":
            return member
        for name, value in sorted(labels.get(relative, {}).items()):
            member.pax_headers[f"SCHILY.xattr.{name}"] = value.decode("utf-8", "surrogateescape")
        return member

    with tarfile.open(path, "w", format=tarfile.PAX_FORMAT, encoding="utf-8") as archive:
        if changed is None:
            archive.add(tree, arcname=".", filter=attach_xattrs)
            return
        paths = changed | {"etc/init", "etc/vintf/manifest.xml", "bin/hw", "lib64"}
        paths.update(path.relative_to(tree).as_posix()
                     for path in (tree / "etc/vintf/manifest").glob("*.xml"))
        paths.update(parent.as_posix() for name in paths.copy() for parent in Path(name).parents)
        for name in sorted(paths):
            archive.add(tree / name, arcname=name, recursive=False, filter=attach_xattrs)
        for name in LEGACY_INIT:
            archive.addfile(tarfile.TarInfo(f"etc/init/.wh.{name}"))


def superblock_checksum(data):
    checksum = 0xffffffff
    for byte in data:
        checksum ^= byte
        for _ in range(8):
            checksum = (checksum >> 1) ^ (0x82f63b78 if checksum & 1 else 0)
    return checksum


def restore_shared_root_label(base, image):
    # The pinned vendor's root reserves only the 16-byte shared-xattr body.
    # Incremental mkfs cannot fit the same label as an inline xattr there.
    root_slot = 52 * 32
    with base.open("rb") as original, image.open("r+b") as rebuilt:
        for stream in (original, rebuilt):
            stream.seek(1024)
            block = stream.read(128)
            if (struct.unpack_from("<I", block)[0], block[12],
                    struct.unpack_from("<H", block, 14)[0],
                    struct.unpack_from("<II", block, 40)) != (0xe0f5e1e2, 12, 52, (0, 0)):
                raise RuntimeError("Unexpected EROFS superblock layout for the pinned root label")
            stream.seek(root_slot)
            inode_format, xattr_count = struct.unpack("<HH", stream.read(4))
            if inode_format & 1 or xattr_count != 2:
                raise RuntimeError("Unexpected EROFS root inode xattr layout")
            stream.seek(root_slot + 32)
        old_body = original.read(16)
        if old_body[4] != 1 or rebuilt.read(16)[4] != 0:
            raise RuntimeError("Expected one shared root xattr in the input")
        rebuilt.seek(root_slot + 32)
        rebuilt.write(old_body)
        rebuilt.seek(1024)
        superblock = bytearray(rebuilt.read(3072))
        struct.pack_into("<I", superblock, 4, 0)
        rebuilt.seek(1028)
        rebuilt.write(struct.pack("<I", superblock_checksum(superblock)))


def write_delta(base, image, output):
    with base.open("rb") as original, image.open("rb") as rebuilt:
        with (output / "vendor-prefix.patch").open("wb") as changes:
            for offset in range(0, base.stat().st_size, 4096):
                old_block = original.read(4096)
                new_block = rebuilt.read(4096)
                if old_block != new_block:
                    changes.write(struct.pack("<Q", offset))
                    changes.write(new_block)
        with (output / "vendor-tail.gz").open("wb") as target:
            with gzip.GzipFile(filename="", mode="wb", fileobj=target, mtime=0, compresslevel=1) as compressed:
                shutil.copyfileobj(rebuilt, compressed)


def verify_tree(source, readback):
    paths = {path.relative_to(source) for path in source.rglob("*")}
    if paths != {path.relative_to(readback) for path in readback.rglob("*")}:
        raise RuntimeError("Rebuilt vendor file list differs from input")
    for path in sorted(paths | {Path(".")}):
        original = source / path
        rebuilt = readback / path
        a, b = original.lstat(), rebuilt.lstat()
        if (a.st_mode, a.st_uid, a.st_gid) != (b.st_mode, b.st_uid, b.st_gid):
            raise RuntimeError(f"Rebuilt vendor permissions differ at {path}")
        if stat.S_ISREG(a.st_mode) and digest(original) != digest(rebuilt):
            raise RuntimeError(f"Rebuilt vendor file differs at {path}")
        if stat.S_ISLNK(a.st_mode) and os.readlink(original) != os.readlink(rebuilt):
            raise RuntimeError(f"Rebuilt vendor symlink differs at {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("vendor", "sdk", "erofs_tools", "output"):
        parser.add_argument(field, type=lambda value: Path(value).resolve())
    parser.add_argument("--incremental", action="store_true")
    parser.add_argument("--sdk36-runtime", action="store_true",
                        help="use the legacy policy types and SDK 36 private runtime libraries")
    args = parser.parse_args()
    if args.incremental and args.sdk36_runtime:
        parser.error("--sdk36-runtime requires a full EROFS rebuild")
    if digest(args.vendor) != VENDOR_SHA or digest(args.sdk) != SDK_SHA:
        raise RuntimeError("Vendor or SDK image does not match the pinned build inputs")
    args.output.mkdir()
    fsck = args.erofs_tools / "fsck/fsck.erofs"
    mkfs = args.erofs_tools / "mkfs/mkfs.erofs"
    shim = args.output / "erofs-capture-xattrs.so"
    subprocess.run(["cc", "-shared", "-fPIC", "-Wall", "-Wextra", "-Werror", "-o", shim,
                    Path(__file__).with_name("erofs-capture-xattrs.c")], check=True)
    source = args.output / "vendor-tree"
    labels = extract(args.vendor, source, args.output / "source-xattrs.tsv", fsck, shim)
    policy_digest = digest(source / "etc/selinux/vendor_sepolicy.cil")
    old_paths = set(labels)
    stage_vendor(args.sdk, source, labels, args.sdk36_runtime)
    archive = args.output / "vendor.tar"
    image = args.output / "vendor.raw"
    mkfs_flags = ["--quiet", "--tar=f", "-zlz4", "-T0"]
    if args.incremental:
        write_archive(source, labels, archive, labels.keys() - old_paths)
        shutil.copyfile(args.vendor, image)
        mkfs_flags += ["--incremental", "--aufs", "--ovlfs-strip=1"]
    else:
        write_archive(source, labels, archive)
        mkfs_flags += ["-U37fcaa16-0000-0000-0000-000000000010", "-LTB371FC_SOFT"]
    subprocess.run([mkfs, *mkfs_flags, image, archive], check=True)
    if args.incremental:
        restore_shared_root_label(args.vendor, image)
    readback = args.output / "readback"
    actual = extract(image, readback, args.output / "readback-xattrs.tsv", fsck, shim)
    changed = sorted(name for name in labels.keys() | actual.keys()
                     if labels.get(name) != actual.get(name))
    if changed:
        raise RuntimeError(f"Rebuilt vendor xattrs differ on {len(changed)} paths: {changed[:8]}")
    if digest(readback / "etc/selinux/vendor_sepolicy.cil") != policy_digest:
        raise RuntimeError("Rebuilt vendor policy changed")
    verify_tree(source, readback)
    if args.incremental:
        write_delta(args.vendor, image, args.output)
    print(f"{digest(image)}  vendor.raw")


if __name__ == "__main__":
    main()
