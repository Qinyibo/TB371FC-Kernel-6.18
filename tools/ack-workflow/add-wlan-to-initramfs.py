#!/usr/bin/env python3
"""Add audited QCA6390 modules and firmware to the test-156 Android handoff."""

import argparse
import gzip
from pathlib import Path
import subprocess
import sys


BEFORE_DISPLAY = "# Graphics bring-up before Android starts its allocator and Composer.\n"
LOAD_WLAN = """# Keep firmware requests in the initramfs namespace until QCA6390 probes.
wlan_loaded=1
while read -r wlan_module; do
    if ! "$bb" insmod "/bin/tb371fc-wlan/$wlan_module" 2>/dev/kmsg; then
        sd_report "WARN: QCA6390 module failed: $wlan_module"
        wlan_loaded=0
        break
    fi
done < /bin/tb371fc-wlan/modules.load
if [ "$wlan_loaded" = 1 ]; then
    wlan_remaining=12
    while [ ! -d /sys/class/ieee80211/phy0 ] && [ "$wlan_remaining" -gt 0 ]; do
        "$bb" sleep 1
        wlan_remaining=$((wlan_remaining - 1))
    done
    if [ -d /sys/class/ieee80211/phy0 ]; then
        sd_report 'QCA6390 mac80211 phy0 ready before Android handoff'
    else
        sd_report 'WARN: QCA6390 phy0 absent at Android handoff'
    fi
fi
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path, help="test-156 initramfs.cpio.gz")
    parser.add_argument("runtime", type=Path, help="audited WLAN runtime staging directory")
    parser.add_argument("gen_init_cpio", type=Path)
    parser.add_argument("out", type=Path, help="new directory for generated init and initramfs")
    args = parser.parse_args()
    args.out.mkdir()

    with gzip.open(args.base, "rb") as archive:
        original = subprocess.check_output(
            ["cpio", "--quiet", "-i", "--to-stdout", "init"], input=archive.read()
        ).decode("utf-8")
    if original.count(BEFORE_DISPLAY) != 1 or LOAD_WLAN in original:
        raise SystemExit("Expected one unmodified Android graphics handoff")
    init = args.out / "init"
    init.write_text(original.replace(BEFORE_DISPLAY, LOAD_WLAN + BEFORE_DISPLAY), encoding="utf-8")
    subprocess.run(["sh", "-n", init], check=True)

    wlan = args.runtime / "test/wlan"
    firmware = sorted((args.runtime / "lib/firmware").glob("**/*"))
    replacements = {"init": init, "bin/tb371fc-wlan/modules.load": wlan / "modules.load"}
    for module in (wlan / "modules.load").read_text().splitlines():
        replacements[f"bin/tb371fc-wlan/{module}"] = wlan / "modules" / module
    replacements.update({str(path.relative_to(args.runtime)): path
                         for path in firmware if path.is_file()})

    repack = Path(__file__).with_name("repack-initramfs.py")
    command = [sys.executable, repack, args.base, args.gen_init_cpio,
               args.out / "initramfs.cpio.gz"]
    for destination, source in replacements.items():
        command.extend(["--replace", f"{destination}={source}"])
    subprocess.run(command, check=True)


if __name__ == "__main__":
    main()
