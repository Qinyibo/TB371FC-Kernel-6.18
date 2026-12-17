#!/usr/bin/env python3
"""Host-only readback of the <DEVICE-SERIAL> 128 GB layout and native UFS boot."""
import argparse
import subprocess

LAYOUT = {
    "metadata": ("sda11", 16777216), "userdata": ("sda15", 112170184704),
    "xbl_a": ("sdb1", 3670016), "xbl_config_a": ("sdb2", 131072),
    "boot_a": ("sde11", 100663296), "boot_b": ("sde34", 100663296),
}
MOUNTS = {
    "/mnt/vendor/persist": "8:2", "/vendor/firmware_mnt": "8:68",
    "/vendor/dsp": "8:73", "/vendor/bt_firmware": "8:69",
}


def verify_mounts(table, vendor):
    paths = {name: [] for name in [*MOUNTS, "/vendor"]}
    for line in table.splitlines():
        left, right = line.split(" - ", 1)
        dev, _, path, flags = left.split()[2:6]
        kind, source = right.split()[:2]
        if "/postinstall" in line or "tb371fc-vendor-loop" in line:
            raise ValueError(line)
        if path in paths:
            paths[path].append((dev, flags.split(","), kind, source))
    for path, entries in paths.items():
        if len(entries) != 1 or "ro" not in entries[0][1]:
            raise ValueError((path, entries))
        dev, _, kind, source = entries[0]
        if path == "/vendor":
            if kind != "erofs" or source != vendor:
                raise ValueError(entries)
        elif dev != MOUNTS[path]:
            raise ValueError(entries)
        print(path, dev, kind, "ro")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("adb")
    args = parser.parse_args()

    def read(cmd):
        return subprocess.check_output(
            [args.adb, "-s", "<DEVICE-SERIAL>", "shell", "set -eu; " + cmd],
            text=True, timeout=12).strip()

    boot_id = read("cat /proc/sys/kernel/random/boot_id")
    print(boot_id, read("cat /proc/uptime"))
    state = read("getprop ro.product.device; getprop ro.boot.slot_suffix; "
                 "getprop ro.boot.flash.locked; getprop sys.boot_completed; "
                 "bootctl is-slot-marked-successful 0; am get-started-user-state 0; "
                 "readlink -f /dev/block/bootdevice/by-name/frp")
    if state.splitlines() != ["tb371fc", "_a", "0", "1", "1", "RUNNING_UNLOCKED", "/dev/block/sda5"]:
        raise ValueError(state)
    for name, (disk, size) in LAYOUT.items():
        target, sectors = read(f"readlink -f /dev/block/by-name/{name}; "
                               f"cat /sys/class/block/{disk}/size").split()
        if target != "/dev/block/" + disk or int(sectors)*512 != size:
            raise ValueError((name, target, sectors))
    verify_mounts(read("cat /proc/1/mountinfo"), read("readlink -f /dev/block/mapper/vendor_a"))
    early = int(read("getprop ro.boottime.init.mount_all.early"))
    print("early mount_all ms", early)
    if early >= 20000 or read("cat /proc/sys/kernel/random/boot_id") != boot_id:
        raise ValueError("mount delay or boot changed")


if __name__ == "__main__":
    main()
