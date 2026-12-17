#!/usr/bin/env python3
"""Inspect one or more Android DT table v0 images without modifying them.

The report is a JSON array in input order.  Each successful element has this
shape::

    {
      "file": "dtbo.img",
      "sha256": "<sha256 of the complete input, including padding>",
      "version": 0,
      "page_size": 4096,
      "count": 2,
      "size": 12288,
      "entries": [
        {
          "index": 0,
          "offset": 4096,
          "length": 4100,
          "id": 1,
          "revision": 0,
          "sha256": "<sha256 of the entry payload>"
        }
      ]
    }

A malformed input is represented by ``{"file": ..., "error": ...}`` and makes
the process exit with status 1.  Only basenames are reported.  Payloads are
never written, and no FDT node content is parsed.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import struct
import sys
from typing import BinaryIO, Sequence

DT_TABLE_MAGIC = 0xD7B7AB1E
FDT_MAGIC = 0xD00DFEED
HEADER_SIZE = 32
ENTRY_SIZE = 32
FDT_PREFIX_SIZE = 8
FDT_MIN_HEADER_SIZE = 36
CHUNK_SIZE = 1024 * 1024

_HEADER = struct.Struct(">8I")
_ENTRY = struct.Struct(">8I")
_FDT_PREFIX = struct.Struct(">II")


class InspectionError(ValueError):
    """A concise, path-free description of an invalid image."""


def _basename(path: str) -> str:
    """Return a display name without exposing a directory path."""
    return os.path.basename(os.path.normpath(path)) or "input"


def _io_reason(exc: OSError) -> str:
    """Return an OS error reason that does not include the input path."""
    return exc.strerror or "I/O error"


def _read_exact(stream: BinaryIO, offset: int, size: int, what: str) -> bytes:
    stream.seek(offset)
    data = stream.read(size)
    if len(data) != size:
        raise InspectionError(f"insufficient data for {what}")
    return data


def _sha256(stream: BinaryIO, offset: int, length: int, what: str) -> str:
    stream.seek(offset)
    digest = hashlib.sha256()
    remaining = length
    while remaining:
        block = stream.read(min(CHUNK_SIZE, remaining))
        if not block:
            raise InspectionError(f"unexpected end of input while reading {what}")
        digest.update(block)
        remaining -= len(block)
    return digest.hexdigest()


def _inspect(path: str) -> dict:
    name = _basename(path)
    if not stat.S_ISREG(os.stat(path).st_mode):
        raise InspectionError("input is not a regular file")

    with open(path, "rb") as stream:
        file_size = os.fstat(stream.fileno()).st_size

        if file_size < HEADER_SIZE:
            raise InspectionError("input is too small for a DT table header")

        raw_header = _read_exact(stream, 0, HEADER_SIZE, "DT table header")
        (
            magic,
            total_size,
            header_size,
            entry_size,
            count,
            entries_offset,
            page_size,
            version,
        ) = _HEADER.unpack(raw_header)

        if magic != DT_TABLE_MAGIC:
            raise InspectionError(f"bad DT table magic 0x{magic:08x}")
        if version != 0:
            raise InspectionError(
                f"unsupported DT table version {version}; only version 0 is supported"
            )
        if header_size < HEADER_SIZE:
            raise InspectionError(
                f"header_size {header_size} is smaller than {HEADER_SIZE}"
            )
        if entry_size < ENTRY_SIZE:
            raise InspectionError(
                f"entry_size {entry_size} is smaller than {ENTRY_SIZE}"
            )
        if page_size == 0:
            raise InspectionError("page_size must be greater than zero")
        if count == 0:
            raise InspectionError("DT table does not contain any entries")
        if total_size < header_size:
            raise InspectionError(
                f"total_size {total_size} is smaller than header_size {header_size}"
            )
        if total_size > file_size:
            raise InspectionError(
                f"DT table extends past end of input "
                f"(total_size {total_size}, input size {file_size})"
            )
        if entries_offset < header_size:
            raise InspectionError("entry table overlaps the DT table header")
        if entries_offset > total_size:
            raise InspectionError("entry table starts past the end of the DT table")

        entries_end = entries_offset + count * entry_size
        if entries_end > total_size:
            raise InspectionError(
                f"entry table extends past the end of the DT table "
                f"(entries end {entries_end}, total_size {total_size})"
            )

        entries = []
        extents = {}

        for index in range(count):
            entry_offset = entries_offset + index * entry_size
            raw_entry = _read_exact(
                stream, entry_offset, ENTRY_SIZE, f"entry {index}"
            )
            (
                dtb_size,
                dtb_offset,
                entry_id,
                revision,
                _custom0,
                _custom1,
                _custom2,
                _custom3,
            ) = _ENTRY.unpack(raw_entry)

            if dtb_size < FDT_MIN_HEADER_SIZE:
                raise InspectionError(
                    f"entry {index}: payload length {dtb_size} is too small "
                    f"for an FDT header"
                )
            if dtb_offset < entries_end:
                raise InspectionError(
                    f"entry {index}: payload overlaps DT table metadata"
                )
            if dtb_offset > total_size:
                raise InspectionError(
                    f"entry {index}: payload starts past the end of the DT table"
                )
            if dtb_size > total_size - dtb_offset:
                raise InspectionError(
                    f"entry {index}: payload extends past the end of the DT table"
                )

            raw_fdt = _read_exact(
                stream, dtb_offset, FDT_PREFIX_SIZE, f"entry {index} FDT header"
            )
            fdt_magic, fdt_total_size = _FDT_PREFIX.unpack(raw_fdt)
            if fdt_magic != FDT_MAGIC:
                raise InspectionError(f"entry {index}: invalid FDT magic")
            if fdt_total_size < FDT_MIN_HEADER_SIZE:
                raise InspectionError(
                    f"entry {index}: invalid FDT total size {fdt_total_size}"
                )
            if fdt_total_size > dtb_size:
                raise InspectionError(
                    f"entry {index}: FDT total size {fdt_total_size} exceeds "
                    f"entry length {dtb_size}"
                )

            extents.setdefault((dtb_offset, dtb_offset + dtb_size), index)
            entries.append(
                {
                    "index": index,
                    "offset": dtb_offset,
                    "length": dtb_size,
                    "id": entry_id,
                    "revision": revision,
                }
            )

        # AOSP's packer shares exact payload ranges for repeated input files.
        # Detect partial overlaps between distinct ranges.
        previous_end = entries_end
        previous_index = None
        digests = {}
        for start, end in sorted(extents):
            index = extents[start, end]
            if start < previous_end:
                raise InspectionError(
                    f"entry {index}: payload overlaps entry {previous_index}"
                )
            digests[start, end - start] = _sha256(stream, start, end - start, f"entry {index} payload")
            previous_end = end
            previous_index = index

        for entry in entries:
            entry["sha256"] = digests[entry["offset"], entry["length"]]

        return {
            "file": name,
            "sha256": _sha256(stream, 0, file_size, "input"),
            "version": version,
            "page_size": page_size,
            "count": count,
            "size": total_size,
            "entries": entries,
        }


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        sys.stderr.write("usage: inspect-dtbo.py IMAGE [IMAGE ...]\n")
        return 2

    reports = []
    failed = False
    for path in args:
        name = _basename(path)
        try:
            reports.append(_inspect(path))
        except InspectionError as exc:
            failed = True
            message = str(exc)
            reports.append({"file": name, "error": message})
            sys.stderr.write(f"{name}: {message}\n")
        except OSError as exc:
            failed = True
            message = _io_reason(exc)
            reports.append({"file": name, "error": message})
            sys.stderr.write(f"{name}: {message}\n")

    try:
        json.dump(reports, sys.stdout, indent=2)
        sys.stdout.write("\n")
    except BrokenPipeError:
        return 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
