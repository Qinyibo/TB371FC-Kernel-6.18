#!/usr/bin/env python3
"""Build a host-side TB371FC TWRP reader candidate from pinned local inputs."""
import argparse
import gzip
import hashlib
import json
import runpy
import struct
import subprocess
import tempfile
from pathlib import Path


inspect = runpy.run_path(str(Path(__file__).with_name("inspect-boot-v2.py")))["inspect_image"]
NODE = "/reserved-memory/ramoops@27e000000"
SNAPSHOT_SCRIPT = "tb371fc-twrp-pstore-snapshot.sh"


def patch_touch_release(library):
    """Apply TW_IGNORE_MAJOR_AXIS_0 behavior to the pinned AArch64 minui build."""
    if hashlib.sha256(library).hexdigest() != "d1695ea5667b902771e59c87d16b1ea2d54e4ca58f3371cd4701613b9a3d6af3":
        raise ValueError("Unexpected TWRP minui library")
    # ev_get's 1-byte dispatch table starts at 0x13c31. The ABS_MT_TOUCH_MAJOR
    # entry (0x30) normally handles zero by overwriting a pending tracking-ID
    # release. Dispatch it to the existing ignore path used for nonzero major.
    offset = 0x13c31 + 0x30
    if library[offset] != 0x2c:
        raise ValueError("Unexpected minui touch-major dispatch entry")
    return library[:offset] + b"\x02" + library[offset + 1:]


def patch_ramdisk(ramdisk, headless, snapshot, fix_touch_release):
    """Modify the selected init actions in the pinned newc archive."""
    archive = gzip.decompress(ramdisk)
    replacements = {}
    if headless:
        replacements[b"init.recovery.service.rc"] = [(
            b"service recovery /system/bin/recovery\n",
            b"service recovery /system/bin/recovery\n    disabled\n",
        )]
    if snapshot:
        mount_pstore = b"    mount pstore pstore /sys/fs/pstore\n"
        tmpfs = b"    mount tmpfs tmpfs /tmp\n"
        if headless:
            replacements[b"init.recovery.qcom.rc"] = [(b"    wait /tmp/recovery.log\n", b"")]
        replacements[b"system/etc/init/hw/init.rc"] = [
            (mount_pstore, b""),
            (tmpfs, tmpfs + mount_pstore
             + f"    exec u:r:recovery:s0 root root -- /system/bin/sh /{SNAPSHOT_SCRIPT}\n".encode()),
        ]
    touch_library = b"system/lib64/libminuitwrp.so" if fix_touch_release else None
    result = bytearray()
    offset = 0
    while archive[offset:offset + 6] == b"070701":
        header = archive[offset:offset + 110]
        size = int(header[54:62], 16)
        namesize = int(header[94:102], 16)
        name = archive[offset + 110:offset + 110 + namesize - 1]
        start = (offset + 110 + namesize + 3) & ~3
        end = (start + size + 3) & ~3
        if name in replacements:
            data = archive[start:start + size]
            for old, new in replacements.pop(name):
                if data.count(old) != 1:
                    raise ValueError(f"Unexpected init action in {name!r}")
                data = data.replace(old, new)
            size_field = f"{len(data):08x}".encode()
            result.extend(archive[offset:offset + 54] + size_field + archive[offset + 62:start]
                          + data + bytes(-len(data) % 4))
        elif name == touch_library:
            result.extend(archive[offset:start] + patch_touch_release(archive[start:start + size])
                          + archive[start + size:end])
            touch_library = None
        elif name == b"TRAILER!!!":
            if touch_library is not None:
                raise ValueError("Missing TWRP minui library in ramdisk")
            if replacements:
                raise ValueError(f"Missing ramdisk init files: {list(replacements)}")
            if snapshot:
                data = Path(__file__).with_name(SNAPSHOT_SCRIPT).read_bytes()
                filename = SNAPSHOT_SCRIPT.encode() + b"\0"
                fields = (0, 0o100644, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(filename), 0)
                result.extend(b"070701" + b"".join(f"{field:08x}".encode() for field in fields))
                result.extend(filename + bytes(-(110 + len(filename)) % 4))
                result.extend(data + bytes(-len(data) % 4))
            result.extend(archive[offset:])
            return gzip.compress(result, mtime=0)
        else:
            result.extend(archive[offset:end])
        offset = end
    raise ValueError("Missing newc trailer")


def patch_trees(bundle, put, get, warm, disable_wlan):
    output = bytearray()
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "board.dtb"
        for _ in range(3):
            magic, size = struct.unpack_from(">II", bundle)
            if magic != 0xd00dfeed or not 40 <= size <= len(bundle):
                raise ValueError("Malformed recovery DTB bundle")
            tree.write_bytes(bundle[:size])
            bundle = bundle[size:]
            subprocess.run([put, "-c", tree, NODE], check=True)
            properties = {"compatible": ("s", ["ramoops"]),
                          "reg": ("x", ["2", "7e000000", "0", "200000"]),
                          "record-size": ("x", ["20000"]),
                          "console-size": ("x", ["100000"])}
            for key, (kind, values) in properties.items():
                subprocess.run([put, "-t", kind, tree, NODE, key, *values], check=True)
                actual = subprocess.check_output([get, "-t", kind, tree, NODE, key], text=True)
                if actual.split() != values:
                    raise ValueError(f"Unexpected {key} in rebuilt DTB")
            subprocess.run([put, tree, NODE, "no-map"], check=True)
            if warm:
                restart = "/soc/restart@c264000"
                compatible = subprocess.check_output(
                    [get, "-t", "s", tree, restart, "compatible"], text=True)
                if compatible.strip() != "qcom,pshold":
                    raise ValueError("Unexpected PS_HOLD restart driver binding")
                subprocess.run([put, tree, restart, "qcom,force-warm-reboot"], check=True)
            if disable_wlan:
                wlan = "/soc/qcom,cnss-qca6390@b0000000"
                compatible = subprocess.check_output([get, "-t", "s", tree, wlan, "compatible"], text=True)
                if compatible.strip() != "qcom,cnss-qca6390":
                    raise ValueError("Unexpected TB371FC WLAN binding")
                subprocess.run([put, "-t", "s", tree, wlan, "status", "disabled"], check=True)
                status = subprocess.check_output([get, "-t", "s", tree, wlan, "status"], text=True)
                if status.strip() != "disabled":
                    raise ValueError("Failed to disable WLAN in the recovery DTB")
            output.extend(tree.read_bytes())
    # Stock bundle ends with a separate 173-byte FDT trailer. Preserve it verbatim.
    if hashlib.sha256(bundle).hexdigest() != "d2e9f7f0e5af85462814eeb07ab5a687d111deb66d3ed9bbe5d536b9e36bb735":
        raise ValueError("Unexpected recovery DTB trailer")
    return bytes(output) + bundle


def build(args):
    source = args.recovery.read_bytes()
    kernel = args.image.read_bytes()
    if hashlib.sha256(source).hexdigest() != "6ce174af2b2bf6ebcec026d94fa95a12037e78ae1c27d3abfe40fbe0008fe7e7":
        raise ValueError("Expected original TB371FC TWRP 3.7.1 image (unpadded)")
    if hashlib.sha256(kernel).hexdigest() != "f93d2d976570a01049d90d17bc132e7fce5ac380f0e284ca32254ff1990f64c6":
        raise ValueError("Expected TB371FC v2.2 #789 uncompressed Image")
    original = inspect(args.recovery)
    page = original["page_size"]
    header = bytearray(source[:page])
    if args.disable_apps_watchdog:
        # Android boot v2 divides one command line between two header fields.
        cmdline = bytes(header[64:576]).rstrip(b"\0") + bytes(header[608:1632]).rstrip(b"\0")
        if b"watchdog_v2.enable=" in cmdline:
            raise ValueError("The original command line already sets watchdog_v2.enable")
        cmdline += b" watchdog_v2.enable=0"
        if len(cmdline) >= 1536:
            raise ValueError("Command line would exceed the boot v2 fields")
        header[64:576] = cmdline[:512].ljust(512, b"\0")
        header[608:1632] = cmdline[512:].ljust(1024, b"\0")
    pos = page
    parts = []
    for name in ("kernel", "ramdisk", "second", "recovery_dtbo", "dtb"):
        size = original.get(name + "_size", 0)
        parts.append(source[pos:pos + size])
        pos += (size + page - 1) // page * page
    parts[0] = kernel
    headless = args.headless_warm or args.headless_warm_snapshot
    snapshot = args.headless_warm_snapshot or args.ui_warm_snapshot
    warm = headless or snapshot
    if warm:
        parts[1] = patch_ramdisk(parts[1], headless, snapshot, args.fix_touch_release)
    parts[4] = patch_trees(parts[4], args.fdtput, args.fdtget, warm, args.disable_wlan)
    struct.pack_into("<I", header, 8, len(kernel))
    struct.pack_into("<I", header, 16, len(parts[1]))
    struct.pack_into("<I", header, 1648, len(parts[4]))
    digest = hashlib.sha1()
    body = bytearray()
    for index, part in enumerate(parts):
        if index == 3:
            struct.pack_into("<Q", header, 1636, page + len(body))
        digest.update(part)
        digest.update(struct.pack("<I", len(part)))
        body.extend(part)
        body.extend(bytes(-len(part) % page))
    header[576:608] = digest.digest() + bytes(12)
    if page + len(body) > 100 * 1024**2:
        raise ValueError("Candidate exceeds the recovery partition")
    with args.out.open("xb") as out:
        out.write(header)
        out.write(body)
    result = inspect(args.out)
    for name, part in zip(("kernel", "ramdisk", "second", "recovery_dtbo", "dtb"), parts):
        if part and result[name + "_sha256"] != hashlib.sha256(part).hexdigest():
            raise ValueError(f"Output {name} failed readback")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("recovery", "image", "out"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--fdtput", default="fdtput")
    parser.add_argument("--fdtget", default="fdtget")
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--headless-warm", action="store_true",
                         help="Disable the recovery UI and request warm PS_HOLD resets")
    variant.add_argument("--headless-warm-snapshot", action="store_true",
                         help="Also capture a RAM-only pstore snapshot during recovery init")
    variant.add_argument("--ui-warm-snapshot", action="store_true",
                         help="Start the TWRP UI and capture an early RAM-only pstore snapshot")
    parser.add_argument("--disable-apps-watchdog", action="store_true",
                        help="Disable the 4.19 apps watchdog for a recovery control")
    parser.add_argument("--disable-wlan", action="store_true",
                        help="Disable the QCA6390 CNSS node in the recovery DTBs")
    parser.add_argument("--fix-touch-release", action="store_true",
                        help="Ignore touch-major zero on TB371FC's tracking-ID touchscreen")
    args = parser.parse_args()
    snapshot = args.headless_warm_snapshot or args.ui_warm_snapshot
    if args.disable_apps_watchdog and not snapshot:
        parser.error("--disable-apps-watchdog requires a snapshot variant")
    if args.disable_wlan and not snapshot:
        parser.error("--disable-wlan requires a snapshot variant")
    if args.fix_touch_release and not args.ui_warm_snapshot:
        parser.error("--fix-touch-release requires --ui-warm-snapshot")
    build(args)
