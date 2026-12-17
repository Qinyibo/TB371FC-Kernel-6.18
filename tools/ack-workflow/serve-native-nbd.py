#!/usr/bin/env python3
"""Serve audited read-only images on the tablet's dedicated USB link."""
import argparse
import errno
import hashlib
import os
from pathlib import Path
import socket
import struct
from concurrent.futures import ThreadPoolExecutor
import time

HOST = "<LAN-IP>"
TABLET = "<LAN-IP>"
EXPORTS = {"system": 3717, "vendor": 3718, "data": 3719}
REQUEST = struct.Struct(">II8sQI")
REPLY = struct.Struct(">II8s")
REQUEST_MAGIC = 0x25609513
REPLY_MAGIC = 0x67446698
MAX_REQUEST_SIZE = 65536 * 512  # ACK nbd.c max_hw_sectors
TRANSFER_CHUNK = 1024 * 1024


def read_request(connection):
    request = bytearray()
    while len(request) < REQUEST.size:
        block = connection.recv(REQUEST.size - len(request))
        if not block:
            if request:
                raise EOFError("Incomplete NBD request")
            return None
        request.extend(block)
    return REQUEST.unpack(request)


def serve_export(name, image, expected):
    with image.open("rb") as source:
        size = os.fstat(source.fileno()).st_size
        if not size or size % 4096 or hashlib.file_digest(source, "sha256").hexdigest() != expected:
            raise ValueError(f"{name}: invalid raw image")
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            deadline = time.monotonic() + 240
            while True:
                try:
                    listener.bind((HOST, EXPORTS[name]))
                    break
                except OSError as exc:
                    if exc.errno != errno.EADDRNOTAVAIL or time.monotonic() >= deadline:
                        raise
                    time.sleep(0.25)
            listener.listen(2)
            listener.settimeout(240)
            print(f"{name}: ready, {size} bytes", flush=True)
            while True:
                connection, peer = listener.accept()
                if peer[0] == TABLET:
                    break
                connection.close()
            with connection:
                served = 0
                try:
                    while (request := read_request(connection)) is not None:
                        magic, command, handle, offset, length = request
                        if magic != REQUEST_MAGIC:
                            raise ValueError(f"{name}: invalid NBD magic")
                        if command == 2:
                            break
                        if command or not 0 < length <= MAX_REQUEST_SIZE or offset + length > size:
                            print(f"{name}: rejected command={command} offset={offset} length={length}", flush=True)
                            connection.sendall(REPLY.pack(REPLY_MAGIC, errno.EINVAL, handle))
                            if command:
                                break
                            continue
                        # Each export has a private file handle, including on Windows.
                        source.seek(offset)
                        connection.sendall(REPLY.pack(REPLY_MAGIC, 0, handle))
                        remaining = length
                        while remaining:
                            chunk = source.read(min(remaining, TRANSFER_CHUNK))
                            if not chunk:
                                raise EOFError(f"{name}: verified image shortened during a read")
                            connection.sendall(chunk)
                            remaining -= len(chunk)
                        served += length
                        if served == length or served // (32 << 20) != (served - length) // (32 << 20):
                            print(f"{name}: served {served} bytes", flush=True)
                finally:
                    print(f"{name}: closed after {served} bytes", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path)
    parser.add_argument("manifest", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--vendor-only", action="store_true")
    mode.add_argument("--usb-only", action="store_true",
                      help="also export the block-aligned compressed data seed")
    parser.add_argument("--data-image", type=Path,
                        help="path to the data seed identified as data.gz.nbd in the manifest")
    args = parser.parse_args()
    if args.data_image is not None and not args.usb_only:
        parser.error("--data-image requires --usb-only")
    hashes = {name: digest for digest, name in
              (line.split() for line in args.manifest.read_text().splitlines())}
    images = {"vendor": "vendor.raw"}
    if not args.vendor_only:
        images = {"system": "system.raw", **images}
    if args.usb_only:
        images["data"] = "data.gz.nbd"
    with ThreadPoolExecutor(max_workers=len(images)) as pool:
        exports = [pool.submit(serve_export, name,
                               args.data_image if name == "data" and args.data_image
                               else args.images / file, hashes[file])
                   for name, file in images.items()]
        for export in exports:
            export.result()


if __name__ == "__main__":
    main()
