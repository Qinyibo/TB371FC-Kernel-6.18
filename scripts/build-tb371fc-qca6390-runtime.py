#!/usr/bin/env python3
"""Stage same-build ath11k modules and authorized QCA6390 diagnostic inputs."""

import argparse
import hashlib
from pathlib import Path
import re
import shutil
import struct
import subprocess


QCA6390_BOARD_MAGIC = b"QCA-ATH11K-BOARD\0"
QCA6390_BOARD_MAX_SIZE = 256 * 1024


def pad_board_field(data):
    return data + bytes(-len(data) % 4)


def board_element(element_id, data):
    return struct.pack("<II", element_id, len(data)) + pad_board_field(data)


def package_board_elf(path, board_name):
    data = path.read_bytes()
    if not data.startswith(b"\x7fELF"):
        raise ValueError(f"Expected an unmodified ELF board file: {path}")
    if len(data) > QCA6390_BOARD_MAX_SIZE:
        raise ValueError(f"ELF exceeds the ath11k QCA6390 board buffer: {path}")
    if not re.fullmatch(r"bus=pci,qmi-chip-id=[0-9]+,qmi-board-id=[0-9]+", board_name):
        raise ValueError(f"Invalid QCA6390 board key: {board_name}")
    # Keep the ELF header: ath11k selects the QMI BDF type from its magic.
    entry = board_element(0, board_name.encode("ascii")) + board_element(1, data)
    return pad_board_field(QCA6390_BOARD_MAGIC) + board_element(0, entry)


def verify_file(path, expected):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch: {path}")


def dependencies(path):
    output = subprocess.check_output(["llvm-readelf", "-p", ".modinfo", path], text=True)
    match = re.search(r"\bdepends=(.*)$", output, re.MULTILINE)
    if match is None:
        raise ValueError(f"Missing modinfo dependencies: {path}")
    return [name for name in match[1].strip().split(",") if name]


def stage_modules(build, runtime, extra_modules=()):
    manifest = {}
    for line in (build / "modules.sha256").read_text().splitlines():
        digest, filename = line.split(maxsplit=1)
        module = Path(filename)
        manifest[module.stem.replace("-", "_")] = (module, digest)
    release = (build / "out/include/config/kernel.release").read_text()
    (runtime / "kernel.release").write_text(release)
    modules = runtime / "modules"
    modules.mkdir()
    ordered = []

    def stage(name):
        if name in ordered:
            return
        source, digest = manifest[name]
        verify_file(source, digest)
        for dependency in dependencies(source):
            stage(dependency.replace("-", "_"))
        subprocess.run(["llvm-strip", "--strip-debug", "-o", modules / source.name, source], check=True)
        ordered.append(name)

    for name in extra_modules:
        stage(name.replace("-", "_"))
    # ath11k requests this by name when adding a peer. The initramfs
    # loads an explicit module list and cannot autoload crypto aliases.
    if "CONFIG_CRYPTO_MICHAEL_MIC=m" in (build / "out/.config").read_text().splitlines():
        stage("michael_mic")
    stage("qrtr_mhi")
    stage("ath11k_pci")
    (runtime / "modules.load").write_text("".join(f"{manifest[name][0].name}\n" for name in ordered))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("linux_build", type=Path)
    parser.add_argument("firmware", type=Path, help="audited amss.bin, m3.bin and optional board-2.bin")
    parser.add_argument("stage", type=Path, help="new staging directory")
    parser.add_argument("--module", action="append", default=[],
                        help="extra module to load before the wireless driver")
    parser.add_argument(
        "--board-elf", nargs=2, metavar=("PATH", "BOARD_KEY"),
        help="wrap an audited OEM ELF in a single-entry board-2.bin",
    )
    args = parser.parse_args()
    board = args.firmware / "board-2.bin"
    board_bytes = None
    if args.board_elf:
        if board.exists():
            parser.error("--board-elf conflicts with an existing board-2.bin")
        elf_path, board_key = args.board_elf
        board_bytes = package_board_elf(Path(elf_path), board_key)

    runtime = args.stage / "test/wlan"
    args.stage.mkdir()
    runtime.mkdir(parents=True)
    stage_modules(args.linux_build, runtime, args.module)
    firmware = args.stage / "lib/firmware/ath11k/QCA6390/hw2.0"
    firmware.mkdir(parents=True)
    for name in ("amss.bin", "m3.bin"):
        shutil.copyfile(args.firmware / name, firmware / name)
    if board_bytes is not None:
        (firmware / board.name).write_bytes(board_bytes)
    elif board.is_file():
        shutil.copyfile(board, firmware / board.name)


if __name__ == "__main__":
    main()
