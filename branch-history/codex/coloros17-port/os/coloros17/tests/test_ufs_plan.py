"""Host-only tests of the UFS mount plan and boot header extraction."""

import hashlib
from pathlib import Path
import runpy
import struct
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
UFS = runpy.run_path(str(SCRIPTS / "plan-ufs.py"))
DTB = runpy.run_path(str(SCRIPTS / "stage-ufs-dtb.py"))


class UfsPlanTests(unittest.TestCase):
    def test_plan_includes_only_the_intended_first_stage_mounts(self):
        images = [{"name": n, "bytes": 4096, "fs": "erofs"} for n in UFS["NAMES"]]
        rows = UFS["mount_rows"](images)
        self.assertEqual([row[1] for row in rows],
                         ["/misc", "/metadata", "/system", "/vendor", "/system_ext", "/product"])
        self.assertEqual(rows[1][2], "ext4")
        self.assertEqual(UFS["dt_overlay"](rows).count('type = "erofs";'), 4)
        placed = UFS["layout"](images)
        self.assertEqual([p["offset"] for p in placed], [1 << 20, 2 << 20, 3 << 20, 4 << 20])
        self.assertEqual(placed[-1]["partition"], "product_a")

    def test_capacity_gate(self):
        with self.assertRaisesRegex(ValueError, "super geometry"):
            UFS["layout"]([{"name": "system", "bytes": UFS["SUPER_SIZE"]}])

    def test_ufs_inputs_require_real_raw_erofs_signatures(self):
        with tempfile.TemporaryDirectory() as work:
            image = Path(work) / "image"
            data = bytearray(4096)
            struct.pack_into("<H", data, 1080, 0xEF53)
            image.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "expected EROFS"):
                UFS["inspect_image"]("system", image, hashlib.sha256(data).hexdigest())
            data[1080:1082] = b"\0\0"
            struct.pack_into("<I", data, 1024, 0xE0F5E1E2)
            image.write_bytes(data)
            self.assertEqual(UFS["inspect_image"]("system", image, hashlib.sha256(data).hexdigest())["fs"],
                             "erofs")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                UFS["inspect_image"]("system", image, "0" * 64)

    def test_frozen_boot_v2_dtb_offset(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "boot"
            header = bytearray(4096)
            header[:8] = b"ANDROID!"
            for offset, val in ((8, 1), (16, 4097), (36, 4096), (40, 2), (1648, 40)):
                struct.pack_into("<I", header, offset, val)
            dtb = struct.pack(">II", 0xD00DFEED, 40) + bytes(32)
            path.write_bytes(header + bytes(4096 * 3) + dtb)
            self.assertEqual(DTB["boot_dtb"](path), dtb)
            struct.pack_into("<I", header, 40, 4)
            path.write_bytes(header + bytes(4096 * 3) + dtb)
            with self.assertRaisesRegex(ValueError, "unexpected TB371FC boot header"):
                DTB["boot_dtb"](path)


if __name__ == "__main__":
    unittest.main()
