#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the actual A17 vendor image against the matching unified build."""
import argparse
import csv
import hashlib
import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path

from elftools.elf.elffile import ELFFile

BOARD = Path(__file__).resolve().parents[2] / "device/lenovo/tb371fc"

# SHA-256 of sorted UTF-8 "vendor/path|file_sha256\n" records, verified
# against SS03 + UG01. Only the 17 SSC and 9 QSEE/Goodix inputs qualify.
APPROVED_4K = "4425dde5c7ce1a6efda268311df88954984ac297b358c19ff246e96ad81d0215"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_reload_firmware(root):
    """Require the same pinned files after switch_root as in the first stage."""
    wifi = Path("firmware/ath11k/QCA6390/hw2.0")
    venus = Path("firmware/qcom/tb371fc")
    required = {wifi / name: b"vendor_tb_ath11k_firmware"
                for name in ("amss.bin", "board-2.bin", "m3.bin")}
    required.update({venus / f"venus.{suffix}": b"vendor_firmware_file"
                     for suffix in ("mdt", "b19", *(f"b{i:02}" for i in range(2, 11)))})
    pins = BOARD / "migration/first-stage/firmware.sha256"
    for line in pins.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        sha, source = line.split()
        item = Path(source).relative_to("lib")
        if item.parent != wifi and not (item.parent == venus and item.name.startswith("venus.")):
            continue
        kind = required.pop(item, None)
        path = root / item
        if kind is None or path.is_symlink() or not path.is_file() or digest(path) != sha:
            raise ValueError(("reload firmware mismatch", item))
        label = os.getxattr(path, "security.selinux", follow_symlinks=False).rstrip(b"\0")
        if label != b"u:object_r:" + kind + b":s0":
            raise ValueError(("reload firmware label mismatch", item, label))
    if required:
        raise ValueError(("missing reload firmware pins", sorted(required)))


def check_vendor_elf(root, config_report):
    with config_report.open() as stream:
        pages = [r for r in csv.DictReader(stream, delimiter="\t")
                 if r["key"] == "CONFIG_ARM64_4K_PAGES"]
    if len(pages) != 1 or pages[0]["actual"] != "y" or pages[0]["result"] != "match":
        raise ValueError(("4 KiB exceptions require the verified 4 KiB kernel", config_report))
    pins = dict(line.split("|") for line in (BOARD / "proprietary-files.txt").read_text().splitlines()
                if line.startswith("vendor/"))
    exceptions = []
    checked = 0
    for path in root.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as stream:
            if stream.read(4) != b"\x7fELF":
                continue
            elf = ELFFile(stream)
            if elf["e_type"] not in ("ET_EXEC", "ET_DYN"):
                continue
            if elf["e_machine"] != "EM_AARCH64" or elf.elfclass != 64:
                # Remote processor firmware is not loaded by Android's linker.
                if path.is_relative_to(root / "firmware") or path.is_relative_to(root / "lib/rfsa"):
                    continue
                raise ValueError(("unexpected Android ELF ABI", path, elf["e_machine"]))
            loads = list(elf.iter_segments("PT_LOAD"))
            if not loads:
                raise ValueError(("missing PT_LOAD", path))
            checked += 1
            if all(p["p_align"] >= 16384 and p["p_align"] % 16384 == 0 and
                   (p["p_vaddr"] - p["p_offset"]) % 16384 == 0
                   for p in loads):
                continue
            name = "vendor/" + path.relative_to(root).as_posix()
            sha = digest(path)
            if pins.get(name) != sha or min(p["p_align"] for p in loads) != 4096:
                raise ValueError(("unapproved ELF page alignment", name, sha))
            exceptions.append(f"{name}|{sha}\n")
    approval = hashlib.sha256("".join(sorted(exceptions)).encode()).hexdigest()
    if approval != APPROVED_4K:
        raise ValueError(("4 KiB exception set differs from approval", sorted(exceptions)))
    print(f"Android ELF64 {checked}, pinned 4 KiB exceptions {len(exceptions)}")


def check_loads(candidate, release):
    with (release / "gate/modules.tsv").open() as stream:
        modules = {r["filename"]: r for r in csv.DictReader(stream, delimiter="\t")}
    loads = set()

    def accept(file, where, seen):
        if file in loads:
            raise ValueError(("duplicate module load", file))
        loads.add(file)
        row = modules[file]
        missing = {s.replace("-", "_") for s in row["depends"].split(",") if s} - seen
        if row["origin"] != where or missing:
            raise ValueError(("module order/location", where, file, missing))
        seen.add(row["name"])

    boot = set()
    order = Path(__file__).with_name("boot.load").read_text().splitlines()
    if order != (release / "modules/boot/modules.load").read_text().splitlines():
        raise ValueError("staged boot order differs from the selected source")
    for file in order:
        accept(file, "boot", boot)
    if loads != {k for k, v in modules.items() if v["origin"] == "boot"}:
        raise ValueError("boot module coverage differs from the ABI report")
    vendor = set()
    init = candidate / "etc/init"
    # init.rc imports hw/init.${ro.hardware}.rc. Audio is a top-level init file.
    hw = init / "hw/init.tb371fc.rc"
    audio = init / "init.tb371fc.audio.rc"
    # init imports hw/init.${ro.hardware}.rc and also parses every top-level
    # rc. The duplicate can repeat mount_all even without a second insmod.
    duplicate = init / hw.name
    if os.path.lexists(duplicate):
        raise ValueError(("duplicate board init entry", duplicate, hw))
    phases = {
        (hw, "early-init"): {"fuse.ko", "sdhci-msm.ko", "qcom_pd_mapper.ko", "qcom_q6v5_pas.ko"},
        (hw, "boot"): {"tb371fc_smb1396_pps.ko", "tb371fc_ctn730.ko",
                       "camcc-sm8250.ko", "i2c-qcom-cci.ko", "s5k4h7.ko",
                       "hi1339_raw.ko", "tb371fc_gt9772.ko",
                       "videobuf2-dma-sg.ko", "qcom-camss.ko"},
        (audio, "post-fs"): {"snd-soc-tfa98xx.ko", "tb371fc_firstcard_listen.ko"},
    }
    for rc, source in ((hw, BOARD / "rootdir" / hw.name), (audio, BOARD / "audio" / audio.name)):
        if rc.is_symlink() or digest(rc) != digest(source):
            raise ValueError(("module rc differs from board source", rc, source))
    for rc in init.rglob("*.rc"):
        allowed = set()
        for line in rc.read_text().splitlines():
            fields = line.split()
            if not fields or fields[0].startswith("#"):
                continue
            if fields[0] in ("on", "service", "import"):
                allowed = set()
                if fields[0] == "on" and len(fields) == 2:
                    allowed = phases.get((rc, fields[1]), set())
                seen = boot.copy()
            if fields[0] == "insmod":
                if len(fields) < 2:
                    raise ValueError(("missing module path", rc, line))
                file = Path(fields[1]).name
                if fields[1] != "/vendor/lib/modules/" + file:
                    raise ValueError(("invalid module path", rc, line))
                if file not in allowed:
                    raise ValueError(("unexpected module trigger", rc, line))
                accept(file, "vendor", seen)
                vendor.add(file)
    optional = set()
    if vendor != {k for k, v in modules.items() if v["origin"] == "vendor"} - optional:
        raise ValueError(("vendor rc coverage", vendor))
    print("load order: boot", len(boot), "vendor rc", len(vendor), "optional", sorted(optional))


def check_display(root, props):
    for key, _, _ in props:
        if key.strip() == "vendor.minigbm.debug":
            raise ValueError("minigbm debug override")
    expected = {"debug.sf.use_phase_offsets_as_durations": "true"}
    for phase in ("late", "early", "earlyGl"):
        for owner, duration in (("sf", "8500000"), ("app", "12888888")):
            expected[f"debug.sf.{phase}.{owner}.duration"] = duration
    for key, value in expected.items():
        actual = [v.strip() for k, _, v in props if k.strip() == key]
        if actual != [value]:
            raise ValueError((key, actual, value))

    etc = root / "etc"
    for path, src in ((etc / "task_profiles.json", "task_profiles.json"),
                      (etc / "fstab.tb371fc", "rootdir/fstab.tb371fc"),
                      (etc / "init/hw/init.tb371fc.rc", "rootdir/init.tb371fc.rc"),
                      (etc / "init/power.tb371fc.rc", "power/power.tb371fc.rc"),
                      (etc / "powerhint.json", "power/powerhint.json")):
        if path.is_symlink() or path.read_bytes() != (BOARD / src).read_bytes():
            raise ValueError(("board input mismatch", src))
    profiles = etc / "task_profiles.json"
    if os.getxattr(profiles, "security.selinux").rstrip(b"\0") != b"u:object_r:vendor_configs_file:s0":
        raise ValueError("task_profiles label")
    entries = json.loads(profiles.read_text())["Profiles"]
    join = [{"Name": "JoinCgroup", "Params": {"Controller": "cpuset", "Path": "display"}}]
    main = [{"Name": "WriteFile", "Params": {"FilePath": "/dev/cpuset/display/cgroup.procs",
                                              "Value": "0"}}]
    if len(entries) != 3 or {p["Name"]: p["Actions"] for p in entries} != {
            "SFMainPolicy": main, "SFRenderEnginePolicy": join, "TB371FCDisplay": join}:
        raise ValueError("display profiles")
    hwc = (etc / "init/hwc3-drm.rc").read_text().splitlines()
    if [line.split() for line in hwc if line.strip().startswith("task_profiles")] != [
            ["task_profiles", "TB371FCDisplay"]]:
        raise ValueError("HWC profile")
    board = (etc / "init/hw/init.tb371fc.rc").read_text()
    for group, cpus in (("display", "4-7"), ("restricted", "0-3"), ("system-background", "0-3")):
        cmd = f"write /dev/cpuset/{group}/cpus "
        if [s.strip() for s in board.splitlines() if s.strip().startswith(cmd)] != [cmd + cpus]:
            raise ValueError(("cpuset", group))
    path = "/dev/cpuctl/top-app/cpu.uclamp.min"
    rc = (etc / "init/power.tb371fc.rc").read_text()
    if f"chown system system {path}\n" not in rc or f"chmod 0644 {path}\n" not in rc:
        raise ValueError("top-app access")
    hints = json.loads((etc / "powerhint.json").read_text())
    node = "TopAppUclampMin"
    if [x for x in hints["Nodes"] if x["Name"] == node or x["Path"] == path] != [
            dict(Name=node, Path=path, Values=["30", "0"], DefaultIndex=1, ResetOnInit=True)]:
        raise ValueError("uclamp node")
    votes = [(v["PowerHint"], v["Duration"], v["Value"]) for v in hints["Actions"] if v["Node"] == node]
    if sorted(votes) != [("ADPF_CPU", 14, "30"), ("INTERACTION", 320, "30"), ("LAUNCH", 600, "30")]:
        raise ValueError(("uclamp actions", votes))
    floors = [(v["Node"], v["Duration"]) for v in hints["Actions"]
              if v["PowerHint"] == "INTERACTION" and v["Node"] != node]
    if sorted(floors) != [(k, 100) for k in ("Cpu0Min", "Cpu4Min", "Cpu7Min", "GpuMin")]:
        raise ValueError(("interaction floors", floors))
    for line in (BOARD / "power/inputs.sha256").read_text().splitlines():
        sha, name = line.split()
        if digest(root / ("lib64" if name.endswith(".so") else "bin/hw") / name) != sha:
            raise ValueError(("power binary", name))


def verify(root, release):
    check_vendor_elf(root, release / "gate/check.tsv")
    # A scaled wallpaper and a non-prerotated UI can independently
    # force all layers onto the client on this dual-DSI display.
    props = [line.partition("=") for line in (root / "build.prop").read_text().splitlines()]
    for key, expected in (("vendor.hwc.drm.scale_with_gpu", "1"),
                          ("ro.opengles.version", "196610"),
                          ("ro.hardware.vulkan", "freedreno"),
                          ("ro.hwui.use_vulkan", "true")):
        values = [value.strip() for name, _, value in props if name.strip() == key]
        if values != [expected]:
            raise ValueError((key, values, expected))
    for suffix, version in (("version", "4206592"), ("level", "1"), ("compute", "0")):
        feature = "android.hardware.vulkan." + suffix
        xml = root / "etc/permissions" / (feature + ".xml")
        entries = ET.parse(xml).getroot().findall("feature")
        if len(entries) != 1 or entries[0].get("name") != feature or entries[0].get("version") != version:
            raise ValueError(("Vulkan declaration", feature, version))
    check_display(root, props)
    memory = root / "etc/init/init.tb371fc.memory.rc"
    if memory.is_symlink() or digest(memory) != digest(BOARD / "memory" / memory.name):
        raise ValueError("memory init differs from board source")
    check_reload_firmware(root)
    modules = release / "modules/vendor"
    with (release / "gate/modules.tsv").open() as table:
        pins = {row["filename"]: row["sha256"] for row in csv.DictReader(table, delimiter="\t")
                if row["origin"] == "vendor"}
    expected = set(Path(__file__).with_name("vendor.list").read_text().splitlines())
    if pins.keys() != expected or {p.name for p in modules.glob("*.ko")} != expected:
        raise ValueError("module build and board inventory differ")
    found = set()
    entries = 0
    for path in [root, *root.rglob("*")]:
        label = os.getxattr(path, "security.selinux", follow_symlinks=False).rstrip(b"\0")
        fields = label.split(b":")
        if len(fields) < 4 or fields[:2] != [b"u", b"object_r"] or fields[2] in (b"", b"unlabeled"):
            raise ValueError(("invalid label", path, label))
        entries += 1
        if path.suffix != ".ko":
            continue
        if path.parent != root / "lib/modules" or path.is_symlink() or path.name not in pins:
            raise ValueError(("unexpected module", path))
        if pins[path.name] != digest(path) or pins[path.name] != digest(modules / path.name):
            raise ValueError(("module content differs", path))
        found.add(path.name)
    if found != expected:
        raise ValueError(("missing modules", sorted(expected - found)))
    check_loads(root, release)
    print(f"vendor entries {entries}, unlabeled 0, matching modules {len(found)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vendor", type=Path, help="root of the mounted EROFS image")
    parser.add_argument("release", type=Path, help="release.sh output")
    args = parser.parse_args()
    verify(args.vendor, args.release)
