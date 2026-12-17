#!/usr/bin/env python3
"""Repack the verified R108 v3 carrier with a measured 6.18 RAM map."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile


OLD_IMAGE_HASH = "659b595567112f24baf96a7a380925df73c1fe489ae3890bba63b7eda3aceff2"
OLD_DTB_HASH = "27848546eba53cb0525ea9a2e7e2fe18e2e90ae7c03ae2b5cca78edf676f65d2"
PROBE_SHA256 = "1249c84fc64c7cd3f482e80510e486aa3aad858a2174c782e13e240702e13ce5"
OLD_STAGE2_HASH = "6a9f71e03455c897085b64d01806661e88adf853394c8fb49ce5c43a2d836248"
SHA_LIST = b"payload/SHA256SUMS"
DTB_ENTRY = b"payload/board.dtb"
SCRIPT_ENTRY = b"bin/load-check"
USB_INIT_ENTRY = b"bin/usb-init"
IMAGE_ENTRY = b"payload/Image"
CMDLINE_ENTRY = b"payload/cmdline"
INITRAMFS_ENTRY = b"payload/initramfs.cpio.gz"
OLD_INITRAMFS_HASH = "28955e465173a6cc7fc48d858b6a386e8a91586c72bb9285dac44d774bdaede5"
OLD_CMDLINE = b"console=ttyMSM0,115200n8 rdinit=/init loglevel=7 raid=noautodetect efi=noruntime\n"
SPLASH_CONSOLE_CMDLINE = OLD_CMDLINE.rstrip(b"\n") + b" earlycon=efifb keep_bootcon\n"
SPLASH_NODE = "/reserved-memory/cont_splash_region@9c000000"
# Stackless AArch64, verified with llvm-objdump. Check EL1/EL2, MMU and
# endianness; paint 8 MiB of the verified splash magenta, then branch back.
# The sequence does not modify x0-x3 or the preserved registers.
FB_TRAMPOLINE = (
    0xd5384249, 0xf100213f, 0x540000a0, 0xf100113f, 0x540001c1,
    0xd5381009, 0x14000002, 0xd53c1009, 0x37000149, 0x37c80129,
    0xd2b38006, 0x52801fe7, 0x72bfffe7, 0xd2a00208, 0x28811cc7,
    0xf1000508, 0x54ffffc1, 0xd5033f9f,
)
# Text renderer for a 2944-pixel, tightly packed splash. It doubles the
# message across the two panel halves and leaves x10 (saved SCTLR) intact.
MMU_TEXT_RENDERER = (
    0xd2b38006, 0xd2983007, 0xf2a00387, 0x8b0700c6, 0x5285c007,
    0x1000032c, 0x528000ed, 0xf840858e, 0x5280020f, 0xaa0e03f0,
    0xaa0603f1, 0x52800469, 0xf240021f, 0x52bfe008, 0x5a9f0108,
    0xd341fe10, 0x5280020b, 0xb9170228, 0xb8004628, 0x7100056b,
    0x54ffffa1, 0x71000529, 0x54fffec1, 0x8b0700c6, 0x710005ef,
    0x54fffe01, 0x710005ad, 0x54fffd81, 0xd5033f9f, 0x1400000f,
)
MMU_ON_GLYPHS = (
    "#...# #...# #...#   .###. #...#",
    "##.## ##.## #...#   #...# ##..#",
    "#.#.# #.#.# #...#   #...# #.#.#",
    "#...# #...# #...#   #...# #..##",
    "#...# #...# #...#   #...# #...#",
    "#...# #...# #...#   #...# #...#",
    "#...# #...# .###.   .###. #...#",
)
MAP_OK_GLYPHS = (
    "#...# .###. ####.   .###. #...#",
    "##.## #...# #...#   #...# #..#.",
    "#.#.# #...# #...#   #...# #.#..",
    "#...# ##### ####.   #...# ##...",
    "#...# #...# #....   #...# #.#..",
    "#...# #...# #....   #...# #..#.",
    "#...# #...# #....   .###. #...#",
)
VA_OK_GLYPHS = (
    "#...# .###.   .###. #...#",
    "#...# #...#   #...# #..#.",
    "#...# #...#   #...# #.#..",
    "#...# #####   #...# ##...",
    "#...# #...#   #...# #.#..",
    ".#.#. #...#   #...# #..#.",
    "..#.. #...#   .###. #...#",
)
C_OK_GLYPHS = (
    ".####   .###. #...#",
    "#....   #...# #..#.",
    "#....   #...# #.#..",
    "#....   #...# ##...",
    "#....   #...# #.#..",
    "#....   #...# #..#.",
    ".####   .###. #...#",
)
WLAN_NODE = "/soc/qcom,cnss-qca6390@b0000000"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def newc_entries(data):
    pos = 0
    while data[pos:pos + 6] == b"070701":
        header = data[pos:pos + 110]
        size = int(header[54:62], 16)
        namesize = int(header[94:102], 16)
        name = data[pos + 110:pos + 109 + namesize]
        payload = (pos + 110 + namesize + 3) & ~3
        end = (payload + size + 3) & ~3
        yield name, pos, payload, size, end
        if name == b"TRAILER!!!":
            return
        pos = end
    raise ValueError("Missing newc trailer")


def patch_archive(data, replacements):
    output = bytearray()
    for name, pos, payload, size, end in newc_entries(data):
        header = data[pos:pos + 110]
        if name in replacements:
            new_data = replacements.pop(name)(data[payload:payload + size])
            output.extend(header[:54] + f"{len(new_data):08x}".encode() + header[62:])
            output.extend(data[pos + 110:payload])
            output.extend(new_data + bytes(-len(new_data) % 4))
        elif name == b"TRAILER!!!":
            if replacements:
                raise ValueError(f"Missing expected archive entries: {list(replacements)}")
            return bytes(output) + data[pos:]
        else:
            output.extend(data[pos:end])
    raise ValueError("Missing newc trailer")


def disable_stage1_wlan(bundle, put, get):
    """Change the CNSS status in the three known R108 board trees."""
    output = bytearray()
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp) / "board.dtb"
        for _ in range(3):
            magic, size = struct.unpack_from(">II", bundle)
            if magic != 0xd00dfeed or not 40 <= size <= len(bundle):
                raise ValueError("Malformed stage-1 DTB bundle")
            tree.write_bytes(bundle[:size])
            bundle = bundle[size:]
            compatible = subprocess.check_output([get, "-t", "s", tree, WLAN_NODE, "compatible"], text=True)
            if compatible.strip() != "qcom,cnss-qca6390":
                raise ValueError("Unexpected R108 WLAN binding")
            subprocess.run([put, "-t", "s", tree, WLAN_NODE, "status", "disabled"], check=True)
            status = subprocess.check_output([get, "-t", "s", tree, WLAN_NODE, "status"], text=True)
            if status.strip() != "disabled":
                raise ValueError("R108 WLAN disable did not survive DTB readback")
            output.extend(tree.read_bytes())
    return bytes(output) + bundle


def branch(source, target):
    delta = target - source
    if delta % 4 or not -(1 << 27) <= delta < (1 << 27):
        raise ValueError("ARM64 branch target outside immediate range")
    return 0x14000000 | ((delta // 4) & 0x03ffffff)


def trace_deferred_probe_entry(image):
    """Print the device name before really_probe in the pinned debug path."""
    call = 0x2f380
    trampoline = 0x210f000  # Alignment padding before _etext in executable text.
    code = (
        0xd0011909, 0x397b0129, 0x340001a9,  # Check driver_deferred_probe_enable.
        0xd503233f, 0xa9be7bfd, 0x910003fd, 0xa90107e0,
        0xf9402801, 0xb5000041, 0xf9400001,  # Load dev_name(dev).
        0x100000c0, 0x977c27d2,  # Load the format and call _printk.
        0xa94107e0, 0xa8c27bfd, 0xd50323bf, 0x17ae0888,  # Restore and tail-call really_probe.
    )
    payload = struct.pack("<16I", *code) + b"\x016probe start: %s\n\0\0"
    if (digest(image) != "dd3bbbdd5d71d99a2532a17de197af20ce2bf11cf29b056160cf96e260db6b72"
            or struct.unpack_from("<3I", image, call - 8) != (0xaa1503e0, 0xaa1303e1, 0x943187b7)
            or image[trampoline:trampoline + len(payload)] != bytes(len(payload))):
        raise ValueError("Unexpected pinned really_probe_debug call or text padding")
    result = bytearray(image)
    struct.pack_into("<I", result, call, branch(call, trampoline) | (1 << 31))
    result[trampoline:trampoline + len(payload)] = payload
    return bytes(result)


def framebuffer_stub(at, target, color):
    words = list(FB_TRAMPOLINE)
    words[11] = 0x52800007 | ((color & 0xffff) << 5)
    words[12] = 0x72a00007 | ((color >> 16) << 5)
    words.append(branch(at + 4 * len(words), target))
    return struct.pack("<" + "I" * len(words), *words)


def mark_linux_return(image, result, site, thunk, original_call, original_word,
                      relocated_word, glyphs, y):
    # The instruction after the call is replayed in padding on the same
    # 4 KiB identity-mapped page, after restoring the original SCTLR.
    if (struct.unpack_from("<II", image, site - 4) != (original_call, original_word)
            or image[thunk:thunk + 44] != bytes(44)
            or site // 4096 != (thunk + 43) // 4096):
        raise ValueError("Unexpected post-call instruction window or identity-map padding")
    result.extend(bytes(-len(result) % 8))
    renderer = len(result)
    # MRS, TBZ M -> relocated instruction, BIC M, DSB, MSR, ISB, then leave
    # the idmap only with M clear. On return restore original SCTLR and ISB.
    resume = thunk + 28
    thunk_words = (
        0xd538100a, 0x3600010a, 0x927ff94b, 0xd5033f9f, 0xd518100b,
        0xd5033fdf, branch(thunk + 24, renderer), 0xd518100a, 0xd5033fdf,
        relocated_word, branch(thunk + 40, site + 4),
    )
    struct.pack_into("<11I", result, thunk, *thunk_words)
    struct.pack_into("<I", result, site, branch(site, thunk))
    append_framebuffer_text(result, glyphs, y, resume)


def append_framebuffer_text(result, glyphs, y, resume):
    splash_offset = y * 11776 + 96 * 4
    words = list(MMU_TEXT_RENDERER)
    words[1] = 0xd2800007 | ((splash_offset & 0xffff) << 5)
    words[2] = 0xf2a00007 | ((splash_offset >> 16) << 5)
    result.extend(struct.pack("<30I", *words))
    for row in glyphs:
        mask = sum(1 << column for column, pixel in enumerate(row) if pixel == "#")
        result.extend(struct.pack("<Q", mask))
    result.extend(struct.pack("<I", branch(len(result), resume)))


def mark_linux_virtual_entry(image, result):
    entry, thunk = 0x38ea700, 0x38d4bd0
    if (struct.unpack_from("<6I", image, entry) != (
            0xd503245f, 0xf00019e4, 0x91180084, 0xd5184104, 0xf9401085, 0x914010bf)
            or image[thunk:thunk + 72] != bytes(72)
            or thunk // 4096 != 0x38d4684 // 4096):
        raise ValueError("Unexpected __primary_switched prologue or identity-map padding")
    result.extend(bytes(-len(result) % 8))
    renderer = len(result)
    # Keep BTI at virtual entry. x0 is the image PA and x8 is the runtime
    # entry VA. Cross into the still-active identity map before clearing M.
    entry_words = (0xd2897a0b, 0xf2a071ab, 0x8b0b000b, 0xd61f0160, 0xd50324df)
    struct.pack_into("<5I", result, entry + 4, *entry_words)
    # Save x8 in x5 across the renderer. Restore SCTLR and replay the original
    # prologue using the saved VA for ADRP before returning to BTI JC at +20.
    thunk_words = (
        0xd50324df, 0xaa0803e5, 0xd538100a, 0x927ff94b, 0xd5033f9f,
        0xd518100b, 0xd5033fdf, branch(thunk + 28, renderer), 0xd518100a,
        0xd5033fdf, 0x910050b0, 0x9274cca4, 0x914cfc84, 0x91180084,
        0xd5184104, 0xf9401085, 0x914010bf, 0xd61f0200,
    )
    struct.pack_into("<18I", result, thunk, *thunk_words)
    append_framebuffer_text(result, VA_OK_GLYPHS, 550, thunk + 32)


def mark_linux_c_entry(image, result):
    entry, thunk = 0x38e035c, 0x38d4c20
    if (struct.unpack_from("<7I", image, entry) != (
            0xd503233f, 0xd100c3ff, 0xa9017bfd, 0xa9024ff4,
            0x910043fd, 0xb0001a40, 0x91180000)
            or struct.unpack_from("<3I", image, 0x38ea768) != (0xb0fffdc5, 0xf90000a4, 0xaa1403e0)
            or image[thunk:thunk + 80] != bytes(80)
            or thunk // 4096 != 0x38d4684 // 4096):
        raise ValueError("Unexpected start_kernel prologue, voffset store, or idmap padding")
    result.extend(bytes(-len(result) % 8))
    renderer = len(result)
    # Keep PACIASP. Read kimage_voffset to translate the thunk VA to its
    # identity-mapped address; the thunk keeps the offset in x5.
    entry_words = (0xf0fffe0b, 0xf940016b, 0x10fa45c5, 0xcb0b00ab, 0xd61f0160, 0xd50324df)
    struct.pack_into("<6I", result, entry + 4, *entry_words)
    # Replay the original stack setup and reconstitute the init_task VA
    # from its physical page before returning through the virtual BTI JC.
    thunk_words = (
        0xd50324df, 0xcb0b00a5, 0xd538100a, 0x927ff94b, 0xd5033f9f,
        0xd518100b, 0xd5033fdf, branch(thunk + 28, renderer), 0xd518100a,
        0xd5033fdf, 0x1005b970, 0x8b050210, 0xd100c3ff, 0xa9017bfd,
        0xa9024ff4, 0x910043fd, 0xb0001aa0, 0x8b050000, 0x91180000, 0xd61f0200,
    )
    struct.pack_into("<20I", result, thunk, *thunk_words)
    append_framebuffer_text(result, C_OK_GLYPHS, 550, thunk + 32)


def set_splash_console(image, result):
    # In the pinned Image, the efifb earlycon table points to 0x396a1f0.
    # Its loads of screen_info.orig_video_isVGA and lfb_base resolve to
    # offsets 0x4118dbf and 0x4118dc8. screen_info is in .data, not BSS.
    at = 0x4118db0
    if (image[0x3ba25e8:0x3ba25e8 + 144] != b"efifb" + bytes(139)
            or struct.unpack_from("<Q", image, 0x3ba25e8 + 144)[0] != 0xffff80008396a1f0
            or struct.unpack_from("<I", image, 0x396a1f0 + 0x4c)[0] != 0x3976fd29
            or image[at:at + 64] != bytes(64)):
        raise ValueError("Unexpected efifb early console or screen_info layout")
    width, height, stride = 2944, 672, 11776
    screen_info = bytearray(64)
    screen_info[0x0f] = 0x70  # VIDEO_TYPE_EFI, the efifb console format.
    struct.pack_into("<HHHII", screen_info, 0x12, width, height, 32, 0x9c000000,
                     stride * height)
    struct.pack_into("<H8B", screen_info, 0x24, stride, 8, 16, 8, 8, 8, 0, 8, 24)
    result[at:at + len(screen_info)] = screen_info


def mark_linux_entry(image, runtime_dtb, fdtget, before_mmu=False, after_mmu=False,
                     after_early_map=False, virtual_entry=False, c_entry=False, splash_console=False):
    if digest(image) != OLD_STAGE2_HASH or image[56:60] != b"ARMd":
        raise ValueError("Entry marker requires the pinned Linux 6.18 ARM64 Image")
    if subprocess.check_output([fdtget, "-t", "x", runtime_dtb, SPLASH_NODE, "reg"],
                               text=True).split() != ["0", "9c000000", "0", "2300000"]:
        raise ValueError("Expected this TB371FC firmware splash memory reservation")

    entry_word, text_offset, image_size, flags = struct.unpack_from("<IQQQ", image, 4)
    if (entry_word >> 26 != 5 or text_offset or flags != 0xa
            or image_size % 4096 or image_size < len(image)):
        raise ValueError("Unexpected raw ARM64 entry header")
    immediate = entry_word & 0x03ffffff
    target = 4 + (immediate - (1 << 26) if immediate & (1 << 25) else immediate) * 4
    if not 64 <= target < len(image):
        raise ValueError("Original ARM64 entry target outside the Image")

    # Place the code beyond the original in-memory extent, including BSS.
    result = bytearray(image)
    result.extend(bytes(image_size - len(result)))
    result.extend(framebuffer_stub(image_size, target, 0xffff00ff))
    if before_mmu:
        # The pinned primary_entry ends with B __primary_switch after __cpu_setup.
        site, continuation = 0x38d4158, 0x38d4674
        if struct.unpack_from("<I", image, site)[0] != branch(site, continuation):
            raise ValueError("Unexpected primary_entry to __primary_switch branch")
        checkpoint = len(result)
        result.extend(framebuffer_stub(checkpoint, continuation, 0xff00ffff))
        struct.pack_into("<I", result, site, branch(site, checkpoint))
    if after_mmu:
        # ADRP x1, early_init_stack keeps its encoding on the same page.
        mark_linux_return(image, result, 0x38d4684, 0x38d4b70, 0x97ffffd0,
                          0xf0006541, 0xf0006541, MMU_ON_GLYPHS, 160)
    if after_early_map:
        # After BL __pi_early_map_kernel, retarget LDR x8 to the unchanged
        # __primary_switched literal at file offset 0x38d46b0.
        site, thunk, literal = 0x38d469c, 0x38d4ba0, 0x38d46b0
        relocated_ldr = 0x58000008 | (((literal - (thunk + 36)) // 4 & 0x7ffff) << 5)
        mark_linux_return(image, result, site, thunk, 0x94004a65,
                          0x580000a8, relocated_ldr, MAP_OK_GLYPHS, 400)
    if virtual_entry:
        mark_linux_virtual_entry(image, result)
    if c_entry:
        mark_linux_c_entry(image, result)
    if splash_console:
        set_splash_console(image, result)
    struct.pack_into("<I", result, 4, branch(4, image_size))
    struct.pack_into("<Q", result, 16, image_size + 4096)
    return bytes(result)


def repack(args):
    inspect = runpy.run_path(str(Path(__file__).with_name("inspect-boot-v2.py")))["inspect_image"]
    image = args.carrier.read_bytes()
    if digest(image) != OLD_IMAGE_HASH:
        raise ValueError("Expected the published watchdog-off R108 v3 image")
    dtb = args.board.read_bytes()
    if dtb[:4] != b"\xd0\x0d\xfe\xed" or not 40 <= len(dtb) < 2 * 1024**2 or digest(dtb) == OLD_DTB_HASH:
        raise ValueError("Expected a regenerated stage-2 DTB below 2 MiB")
    audit = json.loads(args.audit.read_text())
    if audit.get("dtb_sha256") != digest(dtb):
        raise ValueError("Stage-2 DTB does not match the measured RAM audit")
    lo, hi = (int(audit[key], 16) for key in ("kexec_mem_min", "kexec_mem_max_inclusive"))
    if not 0 <= lo < hi < 2**48 or hi - lo < 128 * 1024**2 or lo % 0x200000 or (hi + 1) % 4096:
        raise ValueError("Invalid aligned kexec memory window")

    probe = args.entry_probe.read_bytes() if args.entry_probe else None
    if probe is not None:
        if len(probe) != 96 or probe[56:60] != b"ARMd" or digest(probe) != PROBE_SHA256:
            raise ValueError("Expected the assembled TB371FC PSCI entry probe")

    replacement = probe
    report_initramfs = None
    console_cmdline = SPLASH_CONSOLE_CMDLINE
    if args.splash_console_only:
        console_cmdline = console_cmdline.rstrip(b"\n") + b" video=efifb:off\n"

    if args.splash_initcall_debug:
        console_cmdline = console_cmdline.rstrip(b"\n") + b" initcall_debug\n"

    if args.splash_show_debug:
        console_cmdline = console_cmdline.replace(b" loglevel=7 ", b" loglevel=8 ")

    if args.splash_keep_unused_clocks:
        console_cmdline = console_cmdline.rstrip(b"\n") + b" clk_ignore_unused\n"

    def update_board(old):
        if digest(old) != OLD_DTB_HASH:
            raise ValueError("Unexpected original stage-2 DTB")
        return dtb

    def update_checksums(old):
        needle = OLD_DTB_HASH.encode() + b"  board.dtb"
        if old.count(needle) != 1:
            raise ValueError("Missing original stage-2 DTB checksum")
        new = old.replace(needle, digest(dtb).encode() + b"  board.dtb")
        if replacement is not None:
            needle = OLD_STAGE2_HASH.encode() + b"  Image"
            if new.count(needle) != 1:
                raise ValueError("Missing original stage-2 Image checksum")
            new = new.replace(needle, digest(replacement).encode() + b"  Image")
        if args.splash_console:
            needle = digest(OLD_CMDLINE).encode() + b"  cmdline"
            if new.count(needle) != 1:
                raise ValueError("Missing original stage-2 command-line checksum")
            new = new.replace(needle, digest(console_cmdline).encode() + b"  cmdline")
        if report_initramfs is not None:
            needle = OLD_INITRAMFS_HASH.encode() + b"  initramfs.cpio.gz"
            if new.count(needle) != 1:
                raise ValueError("Missing original stage-2 initramfs checksum")
            new = new.replace(needle, digest(report_initramfs).encode() + b"  initramfs.cpio.gz")
        return new

    def update_loader(old):
        needle = b"/sbin/kexec -c -l ./Image"
        if old.count(needle) != 1:
            raise ValueError("Unexpected original stage-1 loader command")
        limit = f"/sbin/kexec -c -l --mem-min={lo:#x} --mem-max={hi:#x} ./Image".encode()
        new = old.replace(needle, limit)
        if probe is not None or args.host_trigger:
            marker = b'if ! disable_watchdog; then'
            if new.count(marker) != 1:
                raise ValueError("Missing stage-1 pre-handoff check")
            gate = b"""count=10
while [ "$count" -gt 0 ] && [ ! -c /dev/ttyGS0 ]; do
    "$bb" sleep 1
    count=$((count - 1))
done
report 'entry probe ready: waiting for one host trigger'
if [ ! -c /dev/ttyGS0 ] || ! "$bb" timeout -s KILL 45 "$bb" sh -c \
    'IFS= read -r token < /dev/ttyGS0 && [ "$token" = TB371FC-ENTRY ]'; then
    report 'entry probe trigger not received; staying in R108'
    unload_payload
    exit 0
fi
report 'entry probe trigger accepted'
"""
            if probe is None:
                gate = gate.replace(b"entry probe", b"6.18 handoff").replace(b"TB371FC-ENTRY", b"TB371FC-LINUX618")
            new = new.replace(marker, gate + marker)
        if args.stage1_no_wlan:
            marker = b"if ! disable_watchdog; then"
            if new.count(marker) != 1:
                raise ValueError("Missing R108 watchdog check")
            check = f"""wlan=$("$bb" tr -d '\\000' < /sys/firmware/devicetree/base{WLAN_NODE}/status)
if [ "$wlan" != disabled ] || [ -e /sys/bus/platform/drivers/cnss2/b0000000.qcom,cnss-qca6390 ]; then
    report 'handoff cancelled: stage-1 CNSS is active or its DT status is unavailable'
    unload_payload
    exit 1
fi
report 'R108 stage-1 CNSS disabled in runtime device tree'
""".encode()
            new = new.replace(marker, check + marker)
        if args.kernel_usb_shutdown:
            head = new.index(b"report '6.18 handoff armed:")
            execute = new.index(b"\n/sbin/kexec -e\n", head)
            restore = new.index(b"if ! printf", execute)
            unload = new.index(b"unload_payload", restore)
            armed = b"entry probe" if probe is not None else b"6.18 handoff"
            new = (new[:head]
                   + b"report '" + armed + b" armed: kernel shutdown without explicit UDC unbind'\n"
                   + b'"$bb" sleep 12\n'
                   + new[execute:restore]
                   + new[unload:])
        if args.trace_handoff:
            marker = b"\n/sbin/kexec -e\nresult=$?\n"
            if new.count(marker) != 1:
                raise ValueError("Expected a single stage-1 execution call")
            trace = b"""
read -r uptime rest < /proc/uptime
read -r cpus < /sys/devices/system/cpu/online
report "6.18 kexec -e invoking: uptime=$uptime online=$cpus"
/sbin/kexec -e
result=$?
read -r uptime rest < /proc/uptime
report "6.18 kexec -e returned: uptime=$uptime exit=$result"
"""
            if args.trace_handoff_state:
                trace = trace.replace(b"/sbin/kexec -e\nresult=$?\n", b"""/sbin/kexec -e &
kexec_pid=$!
(
    "$bb" sleep 6
    task=/proc/$kexec_pid
    if { IFS= read -r comm < "$task/comm"; } 2>/dev/null && [ "$comm" = kexec ]; then
        wchan=unavailable
        { IFS= read -r wchan < "$task/wchan"; } 2>/dev/null || wchan=unavailable
        report "6.18 kexec task still present: pid=$kexec_pid wchan=$wchan"
        "$bb" cat "$task/stack" 2>/dev/null | while IFS= read -r frame; do
            report "6.18 kexec stack: $frame"
        done
    fi
) &
wait "$kexec_pid"
result=$?
""")
            new = new.replace(marker, trace)
        return new

    def update_usb_report(old):
        marker = b"    printf 'USB and UFS log tail:\\n'\n"
        if old.count(marker) != 1:
            raise ValueError("Missing stage-1 diagnostic report header")
        fields = br"""    printf 'R108 boot ID: '
    "$bb" cat /proc/sys/kernel/random/boot_id
    printf 'R108 PMIC boot and reset reasons:\n'
    "$bb" dmesg | "$bb" grep -i -E 'PMIC@SID[0-9]+:?[[:space:]].*(power-on|power-off|warm reset|restart|reset reason)'
"""
        return old.replace(marker, fields + marker)

    metadata = inspect(args.carrier)
    page = metadata["page_size"]
    header = bytearray(image[:page])
    if args.stage1_single_cpu:
        # The pinned R108 v3 command line is entirely in the first boot v2 field.
        cmdline_start, cmdline_end = 64, 576
        cmdline = header[cmdline_start:cmdline_end].rstrip(b"\0")
        if (b"\0" in cmdline or any(header[608:1632])
                or not cmdline.endswith(b" watchdog_v2.enable=0")):
            raise ValueError("Unexpected stage-1 boot command line")
        cmdline += b" maxcpus=1"
        if len(cmdline) >= cmdline_end - cmdline_start:
            raise ValueError("Stage-1 boot command line exceeds its first field")
        header[cmdline_start:cmdline_end] = cmdline.ljust(cmdline_end - cmdline_start, b"\0")
    pos = page
    parts = []
    names = ("kernel", "ramdisk", "second", "recovery_dtbo", "dtb")
    for name in names:
        size = metadata.get(name + "_size", 0)
        parts.append(image[pos:pos + size])
        pos += (size + page - 1) // page * page
    replacements = {
        DTB_ENTRY: update_board,
        SHA_LIST: update_checksums,
        SCRIPT_ENTRY: update_loader,
    }
    if args.trace_handoff_state:
        replacements[USB_INIT_ENTRY] = update_usb_report
    if args.splash_console:
        def update_cmdline(old):
            if old != OLD_CMDLINE:
                raise ValueError("Unexpected stage-2 command line")
            return console_cmdline

        replacements[CMDLINE_ENTRY] = update_cmdline
    if args.stage1_no_firmware_fallback:
        # The pinned Image's sysctl table relocates ignore_sysfs_fallback to
        # fw_fallback_config + 4. Set its initial value before any probes run.
        kernel = bytearray(parts[0])
        setting = 0x2e687ec
        if (digest(kernel) != "6ed87e9e98feb3d77eeb62ae16ebefd33642d748a2e61820dfcee45328d8efce"
                or struct.unpack_from("<4I", kernel, setting - 4) != (1, 0, 60, 60)):
            raise ValueError("Unexpected R108 firmware fallback defaults")
        struct.pack_into("<I", kernel, setting, 1)
        parts[0] = bytes(kernel)
    original_archive = gzip.decompress(parts[1])
    if args.stage2_full_report:
        for name, _, start, size, _ in newc_entries(original_archive):
            if name == INITRAMFS_ENTRY:
                original_initramfs = original_archive[start:start + size]
                if digest(original_initramfs) != OLD_INITRAMFS_HASH:
                    raise ValueError("Unexpected original stage-2 initramfs")
                init = Path(__file__).with_name("tb371fc-linux618-diagnostic-init.sh").read_bytes()
                archive = patch_archive(gzip.decompress(original_initramfs), {b"init": lambda _: init})
                report_initramfs = gzip.compress(archive, mtime=0)
                replacements[INITRAMFS_ENTRY] = lambda _: report_initramfs
                break
        else:
            raise ValueError("Missing stage-2 initramfs")
    if args.entry_fb:
        for name, _, start, size, _ in newc_entries(original_archive):
            if name == IMAGE_ENTRY:
                replacement = mark_linux_entry(original_archive[start:start + size],
                                               args.entry_fb, args.fdtget, args.entry_fb_before_mmu,
                                               args.entry_fb_after_mmu, args.entry_fb_after_early_map,
                                               args.entry_fb_virtual_entry, args.entry_fb_c_entry,
                                               args.splash_console)
                if args.splash_skip_bad_irq_dump:
                    # In the pinned Image, handle_bad_irq branches to the
                    # descriptor dump after ___ratelimit. The fall-through
                    # counts the bad IRQ and returns to the chained handler.
                    site = 0x17750c
                    if (digest(replacement) != "24289b982b7bea826df2dd567e6b3bd11291eb052780a55985bb93b8db5d397c"
                            or struct.unpack_from("<II", replacement, site - 4) != (0x947d4c91, 0x350002e0)):
                        raise ValueError("Unexpected pinned handle_bad_irq implementation")
                    marked = bytearray(replacement)
                    struct.pack_into("<I", marked, site, 0xd503201f)
                    replacement = bytes(marked)
                if args.splash_trace_deferred_probe:
                    replacement = trace_deferred_probe_entry(replacement)
                if args.ufs_reset_initial_deassert:
                    # active-low reset: logical LOW initially deasserts the line.
                    site = 0x19a0e94
                    if (digest(replacement) != "bd5f07093a1f0374ff07e7273d6c265d7f626ec07ba46e3a99d918b4e7992cc8"
                            or struct.unpack_from("<II", replacement, site) != (0x528000e2, 0x97bd6f5f)):
                        raise ValueError("Unexpected pinned UFS reset GPIO acquisition")
                    marked = bytearray(replacement)
                    struct.pack_into("<I", marked, site, 0x52800062)
                    replacement = bytes(marked)
                image_bytes = struct.unpack_from("<Q", replacement, 16)[0]
                if image_bytes + 0x800000 > hi - lo + 1:
                    raise ValueError("Marked Linux Image leaves insufficient room in the load window")
                break
        else:
            raise ValueError("Missing Linux Image in the carrier")
    if replacement is not None:
        def update_stage2(old):
            if digest(old) != OLD_STAGE2_HASH:
                raise ValueError("Unexpected stage-2 Image")
            return replacement

        replacements[IMAGE_ENTRY] = update_stage2
    archive = patch_archive(original_archive, replacements)
    parts[1] = gzip.compress(archive, mtime=0)
    struct.pack_into("<I", header, 16, len(parts[1]))
    if args.stage1_no_wlan:
        parts[4] = disable_stage1_wlan(parts[4], args.fdtput, args.fdtget)
        struct.pack_into("<I", header, 1648, len(parts[4]))
    body = bytearray()
    id_digest = hashlib.sha1()
    for name, part in zip(names, parts):
        if name == "recovery_dtbo":
            struct.pack_into("<Q", header, 1636, page + len(body))
        id_digest.update(part)
        id_digest.update(struct.pack("<I", len(part)))
        body.extend(part + bytes(-len(part) % page))
    header[576:608] = id_digest.digest() + bytes(12)
    if page + len(body) > 100 * 1024**2:
        raise ValueError("Candidate exceeds the recovery partition size")
    with args.output.open("xb") as fp:
        fp.write(header)
        fp.write(body)
    result = inspect(args.output)
    for name, part in zip(names, parts):
        if part and result[name + "_sha256"] != digest(part):
            raise ValueError(f"Repacked {name} failed readback")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("carrier", "board", "audit", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    entry = parser.add_mutually_exclusive_group()
    entry.add_argument("--entry-probe", type=Path,
                        help="Use a one-shot PSCI reset probe instead of the Linux Image")
    entry.add_argument("--entry-fb", type=Path, metavar="RUNTIME_DTB",
                       help="Mark entry to the pinned Linux Image using a verified TB371FC splash")
    parser.add_argument("--entry-fb-before-mmu", action="store_true",
                        help="Add a second splash marker before __primary_switch")
    parser.add_argument("--entry-fb-after-mmu", action="store_true",
                        help="Render MMU ON when the original __enable_mmu returns")
    parser.add_argument("--entry-fb-after-early-map", action="store_true",
                        help="Render MAP OK when __pi_early_map_kernel returns")
    parser.add_argument("--entry-fb-virtual-entry", action="store_true",
                        help="Render VA OK after entering __primary_switched at its virtual address")
    parser.add_argument("--entry-fb-c-entry", action="store_true",
                        help="Replace VA OK with C OK on reaching start_kernel")
    parser.add_argument("--splash-console", action="store_true",
                        help="Show Linux printk through efifb on the verified firmware splash")
    parser.add_argument("--splash-console-only", action="store_true",
                        help="Keep efifb earlycon but disable the later efifb framebuffer driver")
    parser.add_argument("--splash-initcall-debug", action="store_true",
                        help="Trace second-stage initcalls on the firmware splash console")
    parser.add_argument("--splash-show-debug", action="store_true",
                        help="Show debug-level messages on the second-stage console")
    parser.add_argument("--splash-keep-unused-clocks", action="store_true",
                        help="Skip second-stage unused clock gating during splash diagnostics")
    parser.add_argument("--splash-skip-bad-irq-dump", action="store_true",
                        help="Skip the bad IRQ descriptor dump while retaining IRQ accounting")
    parser.add_argument("--splash-trace-deferred-probe", action="store_true",
                        help="Print the device name before each debug-path probe after deferred probing starts")
    parser.add_argument("--ufs-reset-initial-deassert", action="store_true",
                        help="Initially deassert the active-low UFS reset GPIO in the pinned diagnostic Image")
    parser.add_argument("--host-trigger", action="store_true",
                        help="Wait for a CDC host trigger before executing the Linux handoff")
    parser.add_argument("--kernel-usb-shutdown", action="store_true",
                        help="Let normal kexec shutdown handle USB without a manual UDC unbind")
    parser.add_argument("--stage2-full-report", action="store_true",
                        help="Install the repository diagnostic init in the stage-2 initramfs")
    parser.add_argument("--trace-handoff", action="store_true",
                        help="Record stage-1 uptime and CPU state immediately before kexec -e")
    parser.add_argument("--trace-handoff-state", action="store_true",
                        help="Sample a pending kexec task and report R108 boot ID and PMIC reasons")
    parser.add_argument("--stage1-no-firmware-fallback", action="store_true",
                        help="Disable R108 firmware sysfs fallback from boot in the pinned first-stage Image")
    parser.add_argument("--stage1-single-cpu", action="store_true",
                        help="Boot R108 with maxcpus=1 for a kexec shutdown control")
    parser.add_argument("--stage1-no-wlan", action="store_true",
                        help="Disable CNSS only in the R108 recovery device trees")
    parser.add_argument("--fdtget", default="fdtget")
    parser.add_argument("--fdtput", default="fdtput")
    args = parser.parse_args()
    if args.kernel_usb_shutdown and not (args.entry_probe or args.host_trigger):
        parser.error("--kernel-usb-shutdown requires an explicit host trigger")
    if args.trace_handoff and not args.kernel_usb_shutdown:
        parser.error("--trace-handoff requires --kernel-usb-shutdown")
    if args.trace_handoff_state and not args.trace_handoff:
        parser.error("--trace-handoff-state requires --trace-handoff")
    if args.entry_fb_before_mmu and not args.entry_fb:
        parser.error("--entry-fb-before-mmu requires --entry-fb")
    if args.entry_fb_after_mmu and not args.entry_fb_before_mmu:
        parser.error("--entry-fb-after-mmu requires --entry-fb-before-mmu")
    if args.entry_fb_after_early_map and not args.entry_fb_after_mmu:
        parser.error("--entry-fb-after-early-map requires --entry-fb-after-mmu")
    if args.entry_fb_virtual_entry and not args.entry_fb_after_early_map:
        parser.error("--entry-fb-virtual-entry requires --entry-fb-after-early-map")
    if args.entry_fb_c_entry and not args.entry_fb_virtual_entry:
        parser.error("--entry-fb-c-entry requires --entry-fb-virtual-entry")
    if args.splash_console and not args.entry_fb_c_entry:
        parser.error("--splash-console requires --entry-fb-c-entry")
    if args.splash_console_only and not args.splash_console:
        parser.error("--splash-console-only requires --splash-console")
    if args.splash_initcall_debug and not args.splash_console:
        parser.error("--splash-initcall-debug requires --splash-console")
    if args.splash_show_debug and not args.splash_console:
        parser.error("--splash-show-debug requires --splash-console")
    if args.splash_keep_unused_clocks and not args.splash_console:
        parser.error("--splash-keep-unused-clocks requires --splash-console")
    if args.splash_skip_bad_irq_dump and not args.splash_console:
        parser.error("--splash-skip-bad-irq-dump requires --splash-console")
    if args.splash_trace_deferred_probe and not (args.splash_initcall_debug and args.splash_skip_bad_irq_dump):
        parser.error("--splash-trace-deferred-probe requires --splash-initcall-debug and --splash-skip-bad-irq-dump")
    if args.ufs_reset_initial_deassert and not args.splash_trace_deferred_probe:
        parser.error("--ufs-reset-initial-deassert requires --splash-trace-deferred-probe")
    if args.entry_fb and not args.host_trigger:
        parser.error("--entry-fb requires --host-trigger for an attended test")
    repack(args)
