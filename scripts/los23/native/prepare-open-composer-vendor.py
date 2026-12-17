#!/usr/bin/env python3
"""Install the AOSP Composer v4 service into the diagnostic EROFS vendor."""

import argparse
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

spec = importlib.util.spec_from_file_location(
    "vendor_tools", Path(__file__).with_name("prepare-soft-security-vendor.py")
)
vendor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vendor)

SERVICE = "android.hardware.composer.hwc3-service.drm"
STOCK = "vendor.qti.hardware.display.composer-service"
PRIVATE = Path("lib64/tb371fc-graphics")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("vendor", "system", "sdk", "composer", "erofs_tools", "output"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    parser.add_argument("--readelf", default="llvm-readelf-21")
    args = parser.parse_args()
    if vendor.digest(args.sdk) != vendor.SDK_SHA:
        raise RuntimeError("SDK vendor input checksum mismatch")
    args.output.mkdir()
    shim = args.output / "capture-xattrs.so"
    subprocess.run([
        "cc", "-shared", "-fPIC", "-Wall", "-Wextra", "-Werror", "-o", shim,
        Path(__file__).with_name("erofs-capture-xattrs.c"),
    ], check=True)
    fsck = args.erofs_tools / "fsck/fsck.erofs"
    tree = args.output / "tree"
    labels = vendor.extract(args.vendor, tree, args.output / "source-xattrs.tsv", fsck, shim)

    def inherit(path, template):
        original = (tree / template).stat()
        (tree / path).chmod(original.st_mode & 0o7777)
        os.chown(tree / path, original.st_uid, original.st_gid)
        labels[str(path)] = labels[str(template)].copy()

    binary = Path("bin/hw") / SERVICE
    fragment = Path("etc/vintf/manifest/hwc3-drm.xml")
    rc = Path("etc/init/hwc3-drm.rc")
    shutil.copyfile(args.composer / binary, tree / binary)
    inherit(binary, Path("bin/hw") / STOCK)
    shutil.copyfile(args.composer / fragment, tree / fragment)
    hal = ET.parse(tree / fragment).find("./hal[@format='aidl']")
    if hal is None or (hal.findtext("name"), hal.findtext("version"),
                       hal.findtext("interface/name"), hal.findtext("interface/instance")) != (
        "android.hardware.graphics.composer3", "4", "IComposer", "default",
    ):
        raise ValueError("Expected Composer v4 default VINTF declaration")
    (tree / rc).write_text(
        f"service vendor.hwcomposer-3 /vendor/{binary}\n"
        "    class hal animation\n"
        "    interface aidl android.hardware.graphics.composer3.IComposer/default\n"
        "    user system\n"
        "    group graphics drmrpc\n"
        "    capabilities SYS_NICE\n"
        f"    setenv LD_LIBRARY_PATH /vendor/{PRIVATE}\n",
        encoding="ascii",
    )
    for target, stock in (
        (rc, Path("etc/init") / f"{STOCK}.rc"),
        (fragment, Path("etc/vintf/manifest") / f"{STOCK}.xml"),
    ):
        inherit(target, stock)
        (tree / stock).unlink()
        del labels[str(stock)]
    with (tree / "etc/selinux/vendor_file_contexts").open("a", encoding="ascii") as stream:
        stream.write(
            f"\n/(vendor|system/vendor)/bin/hw/{re.escape(SERVICE)} "
            "u:object_r:hal_graphics_composer_default_exec:s0\n"
        )

    (tree / PRIVATE).mkdir()
    inherit(PRIVATE, Path("lib64"))
    llndk = set(subprocess.check_output([
        "debugfs", "-R", "cat /system/etc/llndk.libraries.txt", args.system,
    ], text=True).splitlines())
    if "libbinder_ndk.so" not in llndk:
        raise RuntimeError("GSI did not expose the Binder NDK LLNDK library")
    pending = [binary]
    copied = set()
    while pending:
        dynamic = subprocess.check_output([args.readelf, "-d", tree / pending.pop()], text=True)
        needed = set(re.findall(r"\(NEEDED\).*Shared library: \[([A-Za-z0-9_.@+-]+)\]", dynamic))
        for library in sorted(needed - llndk - copied):
            path = PRIVATE / library
            subprocess.run([
                "debugfs", "-R", f"dump /lib64/{library} {tree / path}", args.sdk,
            ], check=True, capture_output=True)
            if not (tree / path).is_file() or not (tree / path).stat().st_size:
                raise RuntimeError(f"Missing SDK graphics dependency: {library}")
            inherit(path, Path("lib64/libdrm.so"))
            copied.add(library)
            pending.append(path)

    archive = args.output / "vendor.tar"
    image = args.output / "vendor.raw"
    vendor.write_archive(tree, labels, archive)
    subprocess.run([
        args.erofs_tools / "mkfs/mkfs.erofs", "--quiet", "--tar=f", "-zlz4", "-T0",
        "-U37fcaa16-0000-0000-0000-000000000072", "-LTB371FC_HWC3", image, archive,
    ], check=True)
    readback = args.output / "readback"
    actual = vendor.extract(image, readback, args.output / "readback-xattrs.tsv", fsck, shim)
    if actual != labels:
        raise RuntimeError("Rebuilt vendor xattrs differ")
    vendor.verify_tree(tree, readback)
    print(f"{vendor.digest(image)}  vendor.raw")
    print(f"Verified {len(copied)} private SDK libraries and EROFS file, ownership and xattr readback")


if __name__ == "__main__":
    main()
