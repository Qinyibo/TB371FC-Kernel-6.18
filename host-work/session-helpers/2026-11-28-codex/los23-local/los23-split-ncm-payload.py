"""Split the locked NCM gzip payloads and emit the per-block SHA-256 manifest."""

import argparse
import hashlib
from pathlib import Path

BLOCK_SIZE = 8 * 1024 * 1024


def split(transport, output):
    expected = {}
    for line in (transport / "transport.sha256").read_text().splitlines():
        digest, name = line.split()
        if name in expected:
            raise ValueError(f"Duplicate transport hash: {name}")
        expected[name] = digest

    output.mkdir()
    rows = []
    for name in ("data", "system", "vendor"):
        filename = f"{name}.gz"
        total = hashlib.sha256()
        with (transport / filename).open("rb") as source:
            for index, block in enumerate(iter(lambda: source.read(BLOCK_SIZE), b"")):
                total.update(block)
                sequence = f"{index:05d}"
                (output / f"{name}.{sequence}.gz").write_bytes(block)
                rows.append(f"{name} {sequence} {len(block)} {hashlib.sha256(block).hexdigest()}\n")
        if total.hexdigest() != expected[filename]:
            raise ValueError(f"Transport checksum mismatch: {filename}")
    (output / "chunks.sha256").write_text("".join(rows), encoding="ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transport", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    split(args.transport, args.output)


if __name__ == "__main__":
    main()
