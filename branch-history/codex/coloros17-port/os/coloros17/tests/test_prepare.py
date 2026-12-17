"""Focused tests for payload decoding and publication on the host."""

import bz2
import hashlib
import io
import lzma
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare


def vint(value):
    cells = []
    while value >= 128:
        cells.append((value & 127) | 128)
        value >>= 7
    return bytes([*cells, value])


def field(number, value):
    if isinstance(value, bytes):
        return vint((number << 3) | 2) + vint(len(value)) + value
    return vint(number << 3) + vint(value)


def operation(kind, offset, destination, blob=None):
    data = field(1, kind) + field(6, field(1, destination) + field(2, 1))
    if blob is not None:
        data += field(2, offset) + field(3, len(blob)) + field(8, hashlib.sha256(blob).digest())
    return data


class PayloadTests(unittest.TestCase):
    def test_truncated_varint_and_field(self):
        with self.assertRaisesRegex(ValueError, "varint"):
            prepare.message(b"\x80")
        with self.assertRaisesRegex(ValueError, "truncated"):
            prepare.message(b"\x0a\x04a")

    def test_reconstruct_full_partition_with_zero_and_compressed_blocks(self):
        first, second = b"f" * 4096, b"s" * 4096
        bz, xz = bz2.compress(first), lzma.compress(second)
        source = bz + xz + first
        expected = first + bytes(4096) + second + first
        partition = (len(expected), hashlib.sha256(expected).hexdigest(), {8: [
            operation(8, len(bz), 2, xz), operation(6, 0, 1),
            operation(1, 0, 0, bz), operation(0, len(bz) + len(xz), 3, first),
        ]})
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "image.img"
            prepare.reconstruct(io.BytesIO(source), image, partition, 4096, 0, len(source))
            self.assertEqual(image.read_bytes(), expected)
            with self.assertRaises(FileExistsError):
                prepare.reconstruct(io.BytesIO(source), image, partition, 4096, 0, len(source))
            self.assertEqual(image.read_bytes(), expected)

    def test_hash_failure_does_not_publish(self):
        original = b"x" * 4096
        partition = (4096, "0" * 64, {8: [operation(0, 0, 0, original)]})
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "image.img"
            with self.assertRaisesRegex(ValueError, "operation SHA-256"):
                prepare.reconstruct(io.BytesIO(b"z" * 4096), image, partition, 4096, 0, 4096)
            self.assertFalse(image.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_overlap_and_source_dependency_rejected(self):
        zero = operation(6, 0, 0)
        for partition, error in [
            ((4096, "", {8: [zero, zero]}), "overlapping"),
            ((4096, "", {6: [b"from-old"], 8: [zero]}), "full OTA"),
        ]:
            with self.subTest(error=error), tempfile.TemporaryDirectory() as directory:
                image = Path(directory) / "image.img"
                with self.assertRaisesRegex(ValueError, error):
                    prepare.reconstruct(io.BytesIO(), image, partition, 4096, 0, 0)
                self.assertFalse(image.exists())


if __name__ == "__main__":
    unittest.main()
