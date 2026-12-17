#!/usr/bin/env bash
set -euo pipefail

project=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
previous=$(realpath "${1:?supply the NCM detach build}")
tianma=$(realpath "${2:?supply the prior Tianma hardware run}")
kernel=$(realpath "${3:?supply the configfs kernel output}")
output=${4:?supply a new output directory}
transport=${5:-$previous/transfer}
transport=$(realpath "$transport")
order=${6:-system-first}
watchdog_window=${TB371FC_WATCHDOG_OPEN_TIMEOUT:-}
system_raw=${TB371FC_SYSTEM_RAW:-}
nbd_images=${TB371FC_NBD_IMAGES:-}
if [ -n "$nbd_images" ]; then
    nbd_images=$(realpath "$nbd_images")
    [ -z "$system_raw" ] && [ "${TB371FC_OBSERVE_NCM:-0}" = 0 ] && [ "${TB371FC_REBIND_NCM:-0}" = 0 ] || exit 2
    grep -Fx CONFIG_BLK_DEV_NBD=y "$kernel/kernel.config"
fi
if [ -n "$system_raw" ]; then
    system_raw=$(realpath "$system_raw")
fi
case "$order" in
    system-first|data-first|vendor-first) ;;
    *) printf 'Unknown image order: %s\n' "$order" >&2; exit 2 ;;
esac
cloud=$(realpath "$tianma/../..")
mkbootimg=$cloud/tool-cache/mkbootimg-167f905b0c2bf311fedb039e8b30840176750ae8/repo-github-mirror
sysroot=$cloud/tool-cache/noble-arm64-r108/sysroot
cpio=$tianma/linux/out/usr/gen_init_cpio

(cd "$previous/payload"; sha256sum -c SHA256SUMS)
(cd "$kernel"; sha256sum -c kernel.sha256)
cmp "$kernel/baseline.Image" "$previous/payload/Image"
mkdir "$output"
cd "$output"
mkdir payload transfer
cp "$previous/payload/"{board.dtb,cmdline,memory-audit.json} payload/
cp "$kernel/Image" payload/
if [ -n "$nbd_images" ]; then
    "${TB371FC_CROSS_CC:-aarch64-linux-gnu-gcc-12}" -static -s -O2 -Wall -Wextra -Werror \
        "$project/scripts/los23/native/nbd-attach.c" -o nbd-attach
    printf 'file /bin/tb371fc-nbd-attach %s/nbd-attach 0755 0 0\n' "$PWD" > nbd.files
    "$cpio" -t 0 nbd.files > nbd.cpio
fi
if [ -n "$watchdog_window" ]; then
    [[ "$watchdog_window" =~ ^[1-9][0-9]{0,3}$ ]]
    grep -Eq '(^| )watchdog.open_timeout=[0-9]+( |$)' payload/cmdline
    sed -i "s/watchdog[.]open_timeout=[0-9][0-9]*/watchdog.open_timeout=$watchdog_window/" payload/cmdline
fi

python3 - "$project" "$previous/payload/initramfs.cpio.gz" "$transport" "$order" \
    "${TB371FC_OBSERVE_NCM:-0}" "${TB371FC_REBIND_NCM:-0}" "$system_raw" "$nbd_images" <<'PY'
import gzip
import hashlib
import os
from pathlib import Path
import runpy
import sys

project, old_archive, transport = map(Path, sys.argv[1:4])
order = sys.argv[4]
observe = sys.argv[5] == "1"
rebind = sys.argv[6] == "1"
system_raw = Path(sys.argv[7]).resolve() if sys.argv[7] else None
nbd_images = Path(sys.argv[8]) if sys.argv[8] else None
image_order = {
    "system-first": ("system", "vendor", "data"),
    "data-first": ("data", "system", "vendor"),
    "vendor-first": ("vendor", "data", "system"),
}[order]
repack = runpy.run_path(str(project / "scripts/repack-tb371fc-kexec-ram.py"))
archive = gzip.decompress(old_archive.read_bytes())
members = {
    name: archive[start:start + size]
    for name, _, start, size, _ in repack["newc_entries"](archive)
}
anchor = b'"$bb" umount -l /tb371fc-images'
source = members[b"init"]
if source.count(anchor) != 1:
    raise ValueError("Expected a unique RAM image detach")
fragment = (project / "scripts/los23/native/volatile-misc.sh").read_bytes()
init = source.replace(anchor, fragment + anchor)
if (transport / "chunk-list").exists():
    chunks = (transport / "chunk-list").read_bytes()
    receive = (project / "scripts/los23/native/receive-ncm-chunks.sh").read_bytes()
    original = b"""    if ! (set -o pipefail; /bin/tb371fc-ncm-receive "$size" ncm 2>/dev/kmsg |"""
    if init.count(original) != 1 or init.count(b"while read -r name cloud_size digest; do\n") != 1:
        raise ValueError("Unexpected NCM receive pipeline")
    marker = b"while read -r name cloud_size digest; do\n"
    fragment = b"chunk_manifest='" + chunks.rstrip(b"\n") + b"'\n" + receive
    init = init.replace(marker, fragment + marker)
    init = init.replace(original, b'    if ! (set -o pipefail; receive_chunks "$name" "$size" |')
    start = init.index(b"    printf '<6>TB371FC_ANDROID_IMAGE_READY")
    end = init.index(b"    if ! (set -o pipefail; receive_chunks", start)
    init = init[:start] + b"    size=$cloud_size\n" + init[end:]
    Path("transfer/chunk-list").write_bytes(chunks)
if observe:
    if not (transport / "chunk-list").exists() or order == "system-first":
        raise ValueError("NCM observation requires a chunked data-first or vendor-first control")
    start = b"while read -r name cloud_size digest; do\n"
    end = b'done < /tb371fc-image-list\n'
    if init.count(start) != 1 or init.count(end) != 1:
        raise ValueError("Unexpected image receive loop")
    observer = (project / "scripts/los23/native/observe-ncm.sh").read_bytes()
    start_observer = b'''    if [ "$name" = %s ]; then
        observe_ncm "$name" &
        observer_pid=$!
    fi
''' % image_order[-1].encode()
    stop_observer = b'''if [ -n "${observer_pid:-}" ]; then
    kill "$observer_pid" 2>/dev/null || :
    wait "$observer_pid" 2>/dev/null || :
fi
if [ -d "$trace_instance" ]; then
    "$bb" rmdir "$trace_instance"
fi
"$bb" umount "$trace_mount" 2>/dev/null || :
'''
    init = init.replace(start, observer + b"\n" + start + start_observer)
    init = init.replace(end, end + stop_observer)
if rebind:
    if not (transport / "chunk-list").exists():
        raise ValueError("NCM rebinding requires a chunked transfer")
    loop = b"while read -r name cloud_size digest; do\n"
    if init.count(loop) != 1:
        raise ValueError("Unexpected image receive loop")
    snippet = (project / "scripts/los23/native/rebind-ncm.sh").read_bytes()
    block = b'    if [ "$name" = %s ]; then\n' % image_order[-1].encode()
    block += b"".join(b"        " + line for line in snippet.splitlines(keepends=True))
    init = init.replace(loop, loop + block + b"    fi\n")
if system_raw:
    if not (transport / "chunk-list").exists() or order != "vendor-first":
        raise ValueError("The zram system control requires a chunked vendor-first transfer")
    hashes = {name: value for value, name in (
        line.split() for line in (transport / "images.sha256").read_text().splitlines()
    )}
    with system_raw.open("rb") as image:
        digest = hashlib.sha256()
        for block in iter(lambda: image.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != hashes["system.raw"]:
        raise ValueError("The system zram input must match the transport manifest")
    size = system_raw.stat().st_size
    if not size or size % 4096:
        raise ValueError("System image size must be aligned to 4096 bytes")
    receiver = b'''    if ! (set -o pipefail; receive_chunks "$name" "$size" |
        "$bb" gunzip -c | /bin/tb371fc-sparse "/tb371fc-images/$name.raw"); then
        abort_transfer "receive failed for $name"
    fi
    printf '%s  %s\\n' "$digest" "/tb371fc-images/$name.raw"'''
    replacement = b'''    image_path=/tb371fc-images/$name.raw
    if [ "$name" = system ]; then
        image_path=$system_zram
        if ! (set -o pipefail; receive_chunks "$name" "$size" |
            "$bb" gunzip -c | "$bb" dd of="$image_path" bs=1M 2>/dev/kmsg); then
            abort_transfer 'system zram receive failed'
        fi
        read -r zram_stats < "$system_zram_sysfs/mm_stat"
        log "system zram mm_stat $zram_stats"
    elif ! (set -o pipefail; receive_chunks "$name" "$size" |
        "$bb" gunzip -c | /bin/tb371fc-sparse "$image_path"); then
        abort_transfer "receive failed for $name"
    fi
    printf '%s  %s\\n' "$digest" "$image_path"'''
    loop = b"while read -r name cloud_size digest; do\n"
    system_loop = b'"$bb" losetup -r /dev/loop0 /tb371fc-images/system.raw'
    if any(init.count(marker) != 1 for marker in (loop, receiver, system_loop)):
        raise ValueError("Unexpected system image setup")
    zram = (project / "scripts/los23/native/zram-system.sh").read_bytes()
    init = init.replace(loop, f"system_zram_size={size}\n".encode() + zram + loop)
    init = init.replace(receiver, replacement)
    init = init.replace(system_loop, b'"$bb" losetup -r /dev/loop0 "$system_zram"')
if nbd_images:
    if not (transport / "chunk-list").exists():
        raise ValueError("NBD trial requires chunked data transfer")
    hashes = {name: value for value, name in (
        line.split() for line in (transport / "images.sha256").read_text().splitlines()
    )}
    args = []
    for name, number in (("system", 0), ("vendor", 1)):
        filename = f"{name}.raw"
        with (nbd_images / filename).open("rb") as image:
            sample = hashlib.sha256(image.read(4096)).hexdigest()
            image.seek(0)
            if hashlib.file_digest(image, "sha256").hexdigest() != hashes[filename]:
                raise ValueError(f"Incorrect {filename} for NBD")
            size = image.tell()
        if not size or size % 4096:
            raise ValueError(f"Incorrect {filename} size")
        args.append(f"attach_nbd {number} {3717 + number} {size} {sample}\n")
    start = init.index(b'"$bb" kill "$dhcp_pid" 2>/dev/null || :\n')
    end_anchor = b'"$bb" losetup /dev/loop2'
    end = init.index(end_anchor, start)
    attach = (project / "scripts/los23/native/attach-nbd.sh").read_bytes()
    init = init[:start] + attach + "".join(args).encode() + init[end:]
    if os.environ.get("TB371FC_NBD_ISOLATE_NET") == "1":
        handoff = b'exec /bin/tb371fc-android-guard handoff'
        if init.count(handoff) != 1:
            raise ValueError("Unexpected Android handoff")
        init = init.replace(handoff, b'exec "$bb" unshare -n /bin/tb371fc-android-guard handoff')
Path("init").write_bytes(init)
Path("baseline.init").write_bytes(source)
Path("fstab.first").write_bytes(members[b"fstab.tb371fc"])
replacements = {b"init": lambda _: init}
manifest = members[b"tb371fc-image-list"]
if (transport / "transport.sizes").exists():
    digests = {name: digest for digest, name in
               (line.split() for line in (transport / "images.sha256").read_text().splitlines())}
    sizes = {name: size for size, name in
             (line.split() for line in (transport / "transport.sizes").read_text().splitlines())}
    rows = []
    for name, size, digest in (line.split() for line in manifest.decode().splitlines()):
        expected = digests[f"{name}.raw"]
        if name == "data":
            size, digest = sizes["data.gz"], expected
        elif nbd_images and name == "vendor":
            digest = expected
        elif expected != digest:
            raise ValueError(f"Unexpected change to {name} raw digest")
        rows.append(f"{name} {size} {digest}\n")
    manifest = "".join(rows).encode()
if (transport / "chunk-list").exists():
    totals = {}
    for name, _, size, _ in (line.split() for line in chunks.decode().splitlines()):
        totals[name] = totals.get(name, 0) + int(size)
    manifest = "".join(
        f"{name} {totals[name]} {digest}\n"
        for name, _, digest in (line.split() for line in manifest.decode().splitlines())
    ).encode()
if order != "system-first":
    rows = manifest.splitlines(keepends=True)
    manifest = b"".join(sorted(rows, key=lambda row: image_order.index(row.split()[0].decode())))
if nbd_images:
    manifest = b"".join(row for row in manifest.splitlines(keepends=True) if row.startswith(b"data "))
    fragment = Path("nbd.cpio").read_bytes()
    trailer = next(header for name, header, *_ in repack["newc_entries"](archive) if name == b"TRAILER!!!")
    fragment_trailer = next(header for name, header, *_ in repack["newc_entries"](fragment) if name == b"TRAILER!!!")
    archive = archive[:trailer] + fragment[:fragment_trailer] + archive[trailer:]
if manifest != members[b"tb371fc-image-list"]:
    replacements[b"tb371fc-image-list"] = lambda _: manifest
Path("transfer/image-list").write_bytes(manifest)
Path("payload/initramfs.cpio.gz").write_bytes(
    gzip.compress(repack["patch_archive"](archive, replacements), mtime=0)
)
PY
bash -n init
diff -u --label baseline/init --label candidate/init baseline.init init > transfer/init.diff || [ "$?" -eq 1 ]

board=payload/board.dtb
android=/firmware/android
fstab=$android/fstab
if fdtget -l "$board" "$android" >/dev/null 2>&1; then
    printf 'Expected no existing Android device-tree fstab\n' >&2
    exit 1
fi
fdtput -p -ts "$board" "$android" compatible android,firmware
fdtput -p -ts "$board" "$fstab" compatible android,fstab
# Match the first-stage mounts and expose the raw loop device to bootloader_message.
while read -r dev mountpoint type mount_flags manager_flags; do
    entry=$fstab/${mountpoint#/}
    fdtput -p -ts "$board" "$entry" dev "$dev"
    fdtput -ts "$board" "$entry" type "$type"
    fdtput -ts "$board" "$entry" mnt_flags "$mount_flags"
    fdtput -ts "$board" "$entry" fsmgr_flags "$manager_flags"
    for property in dev type mnt_flags fsmgr_flags; do
        printf '%s %s %s\n' "$entry" "$property" "$(fdtget -ts "$board" "$entry" "$property")"
    done
done < <(cat fstab.first; printf '/dev/block/loop3 /misc emmc defaults defaults\n') > transfer/dt-fstab.txt
cp "$board" baseline.dtb
fdtput -r baseline.dtb "$android"
diff -u <(dtc -sq -I dtb -O dts "$previous/payload/board.dtb") \
        <(dtc -sq -I dtb -O dts baseline.dtb)
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)

export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
image=$PWD/transfer/tb371fc-android16-firststage.img
bash "$tianma/project/scripts/build-tb371fc-r108-recovery-load-check.sh" \
    --source-handoff --reboot-helper "$tianma/linux/tb371fc-reboot" \
    "$tianma/recovery/pinned-v37/kernel" \
    "$cloud/runs/recovery-package-20261128/input/recovery-a-full-rollback.img" \
    "$sysroot/usr/bin/busybox" "$cpio" "$mkbootimg" "$sysroot" "$PWD/payload" "$image"
python3 "$project/scripts/extract-tb371fc-qemu-inputs.py" "$image" readback
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp "payload/$name" "readback/$name"
done
(cd transfer; sha256sum tb371fc-android16-firststage.img > recovery.sha256)
cp payload/SHA256SUMS transfer/stage2.sha256
cp "$kernel/"{kernel.config,kernel.sha256} transfer/
cp "$transport/"{images.sha256,transport.sha256} transfer/
