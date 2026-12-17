"""Write the 2944×1840 XRGB8888 test pattern to standard output."""

import struct
import sys


WIDTH = 2944
HEIGHT = 1840
COLORS = (0xFFFFFF, 0xFFFF00, 0x00FFFF, 0x00FF00, 0xFF00FF, 0xFF0000, 0x0000FF, 0x000000)
row = b"".join(struct.pack("<I", color) * (WIDTH // len(COLORS)) for color in COLORS)
sys.stdout.buffer.write(row * HEIGHT)
