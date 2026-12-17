import os
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import make_super_and_vbmeta as images


class UfsImagesTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.system, self.vendor, self.output = (
            Path(work.name) / name for name in ("system.raw", "vendor.raw", "super.img")
        )
        self.old = b"mount_all /fstab.tb371fc --late"
        self.new = b"mount_all /vendor/fstab0 --late"
        self.block = images.LP_BLOCK_SIZE
        self.system.write_bytes(self.old.ljust(self.block, b"\0"))
        self.vendor.write_bytes(b"V" * self.block)

    def test_marker_spans_read_boundary(self):
        source = b"A" * (images.COPY_BUFFER_SIZE - 5) + self.old
        source = source.ljust(images.COPY_BUFFER_SIZE + self.block, b"\0")
        self.system.write_bytes(source)
        images.patch_system_raw_for_ufs(self.system, self.output)
        self.assertEqual(self.system.read_bytes(), source)
        self.assertEqual(self.output.read_bytes(), source.replace(self.old, self.new))
        mtime = self.output.stat().st_mtime_ns
        images.patch_system_raw_for_ufs(self.output, self.output)
        self.assertEqual(self.output.stat().st_mtime_ns, mtime)

    def test_missing_or_ambiguous_marker_preserves_outputs(self):
        for markers in (b"", self.old * 2, self.new * 2, self.old + self.new):
            with self.subTest(markers=markers):
                self.output.write_bytes(b"previous")
                self.system.write_bytes(markers.ljust(self.block, b"\0"))
                with self.assertRaises(RuntimeError):
                    images.patch_system_raw_for_ufs(self.system, self.output)
                self.assertEqual(self.output.read_bytes(), b"previous")

    def test_invalid_raws_preserve_output(self):
        for data in (b"", b"x", struct.pack("<I", images.SPARSE_HEADER_MAGIC).ljust(self.block, b"\0")):
            with self.subTest(length=len(data)):
                self.vendor.write_bytes(data)
                self.output.write_bytes(b"previous")
                with self.assertRaises(ValueError):
                    images.make_super_sparse(self.system, self.vendor, self.output)
                self.assertEqual(self.output.read_bytes(), b"previous")

    def test_group_capacity(self):
        with patch.object(images, "LP_GROUP_MAX_SIZE", self.block * 2 - 1):
            with self.assertRaisesRegex(ValueError, "group capacity"):
                images.make_super_sparse(self.system, self.vendor, self.output)

    def test_short_read_does_not_publish_partial_image(self):
        layout = images.partition_layout

        def truncate_after_layout(system, vendor):
            parts = layout(system, vendor)
            self.vendor.write_bytes(b"")
            vendor.seek(0, os.SEEK_END)
            vendor.seek(0)
            return parts

        self.output.write_bytes(b"previous")
        with patch.object(images, "partition_layout", truncate_after_layout):
            with self.assertRaisesRegex(OSError, "became shorter"):
                images.make_super_sparse(self.system, self.vendor, self.output)
        self.assertEqual(self.output.read_bytes(), b"previous")

    def test_aliases_preserve_input(self):
        for make_alias in (os.link, os.symlink):
            make_alias(self.vendor, self.output)
            with self.assertRaises(ValueError):
                images.make_super_sparse(self.system, self.vendor, self.output)
            self.assertEqual(self.vendor.read_bytes(), b"V" * self.block)
            self.output.unlink()

    def test_sparse_layout_and_metadata_backups(self):
        images.make_super_sparse(self.system, self.vendor, self.output)
        with self.output.open("rb") as output:
            header = struct.unpack("<IHHHHIIII", output.read(28))
            self.assertEqual(header[:6], (0xED26FF3A, 1, 0, 28, 12, self.block))
            self.assertEqual(header[6], images.LP_SUPER_SIZE // self.block)
            chunks = []
            for _ in range(header[7]):
                kind, _, blocks, length = struct.unpack("<HHII", output.read(12))
                chunks.append((kind, blocks, output.read(length - 12)))
            self.assertEqual(output.read(), b"")
        self.assertEqual(sum(blocks for _, blocks, _ in chunks), header[6])
        self.assertEqual([kind for kind, _, _ in chunks], [0xCAC1, 0xCAC1, 0xCAC3, 0xCAC1, 0xCAC3])
        metadata = chunks[0][2]
        self.assertEqual(metadata[4096:8192], metadata[8192:12288])
        self.assertEqual(metadata[12288:143360], metadata[143360:274432])
        self.assertEqual(chunks[1][2], self.system.read_bytes())
        self.assertEqual(chunks[3][2], self.vendor.read_bytes())


if __name__ == "__main__":
    unittest.main()
