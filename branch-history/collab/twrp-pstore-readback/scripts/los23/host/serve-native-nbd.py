#!/usr/bin/env python3
"""Serve two audited raw images on the tablet's dedicated USB link."""
import argparse
import errno
import hashlib
import os
from pathlib import Path
import socket
import struct
from concurrent.futures import ThreadPoolExecutor
import time

HOST = "192.168.237.1"
TABLET = "192.168.237.2"
EXPORTS = {"system": 3717, "vendor": 3718}
REQUEST = struct.Struct(">II8sQI")
REPLY = struct.Struct(">II8s")
REQUEST_MAGIC = 0x25609513
REPLY_MAGIC = 0x67446698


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
                        if command or not 0 < length <= 1024 * 1024 or offset + length > size:
                            connection.sendall(REPLY.pack(REPLY_MAGIC, errno.EINVAL, handle))
                            if command:
                                break
                            continue
                        data = os.pread(source.fileno(), length, offset)
                        if len(data) != length:
                            connection.sendall(REPLY.pack(REPLY_MAGIC, errno.EIO, handle))
                            break
                        connection.sendall(REPLY.pack(REPLY_MAGIC, 0, handle) + data)
                        served += length
                        if served == length or served // (32 << 20) != (served - length) // (32 << 20):
                            print(f"{name}: served {served} bytes", flush=True)
                finally:
                    print(f"{name}: closed after {served} bytes", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    hashes = {name: digest for digest, name in
              (line.split() for line in args.manifest.read_text().splitlines())}
    with ThreadPoolExecutor(max_workers=len(EXPORTS)) as pool:
        exports = [pool.submit(serve_export, name, args.images / f"{name}.raw", hashes[f"{name}.raw"])
                   for name in EXPORTS]
        for export in exports:
            export.result()


if __name__ == "__main__":
    main()
