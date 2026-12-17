#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exercise regression checks with real manifests in an isolated directory."""
from pathlib import Path
import csv
import subprocess
import sys
import tempfile


def run(config, modules, target, expected, text, *options):
    proc = subprocess.run([sys.executable, "-B", Path(__file__).with_name("check.py"),
                           config, modules, target, "--abi", "board", *options],
                          text=True, stdout=subprocess.PIPE)
    if proc.returncode != expected or text not in proc.stdout:
        raise RuntimeError((proc.returncode, text, proc.stdout))
    print(target.name, "PASS", proc.stdout.splitlines()[-1])


def main():
    config, manifest = map(Path, sys.argv[1:])
    with tempfile.TemporaryDirectory() as scratch:
        d = Path(scratch)
        run(config, manifest, d/"baseline", 0, "blocking mismatches: 0", "--require-m3")
        for symbol in ("ARM64_4K_PAGES", "DEBUG_INFO_BTF", "PM_WAKELOCKS", "KPROBE_EVENTS", "FUSE_BPF",
                       "UHID", "EXFAT_FS", "UCLAMP_TASK_GROUP", "LRU_GEN_ENABLED"):
            key = "CONFIG_" + symbol
            altered = d/(symbol + ".config")
            altered.write_text(config.read_text().replace(key+"=y\n", "# "+key+" is not set\n"))
            run(altered, manifest, d/symbol, 1, key+" y n", "--require-m3")
        with manifest.open() as fp:
            rows = list(csv.reader(fp, delimiter="\t"))
        bad = d/"missing.tsv"
        with bad.open("w", newline="") as fp:
            csv.writer(fp, delimiter="\t").writerows(row for row in rows if row[0] != "ath11k_pci")
        run(config, bad, d/"no-wifi-module", 1, "ath11k_pci packaged")
        with (d/"duplicate.tsv").open("w", newline="") as fp:
            csv.writer(fp, delimiter="\t").writerows(rows + [rows[1]])
        run(config, d/"duplicate.tsv", d/"duplicate", 1, "DUPLICATE")
        unversioned = [row.copy() for row in rows]
        wifi = next(row for row in unversioned if row[0] == "cfg80211")
        wifi[rows[0].index("unversioned")] = "inet_csk_get_port"
        with (d/"unversioned.tsv").open("w", newline="") as fp:
            csv.writer(fp, delimiter="\t").writerows(unversioned)
        run(config, d/"unversioned.tsv", d/"unversioned", 1,
            "UNVERSIONED cfg80211.ko inet_csk_get_port")
        rows[1][rows[0].index("board_errors")] = "module_layout"
        with (d/"abi.tsv").open("w", newline="") as fp:
            csv.writer(fp, delimiter="\t").writerows(rows)
        run(config, d/"abi.tsv", d/"bad-crc", 1, "ABI "+rows[1][2]+" module_layout")


if __name__ == "__main__":
    main()
