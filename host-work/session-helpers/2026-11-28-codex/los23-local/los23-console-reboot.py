from pathlib import Path
import os
import sys
import time

import serial
from serial.tools import list_ports

destination = Path(sys.argv[1])
requested = os.environ.get("TB371FC_CDC_PORT")
ports = [
    p for p in list_ports.comports()
    if p.vid == 0x1D6B and p.pid == 0x0104
    and p.serial_number in (None, "", "TB371FC-LINUX618-DIAG")
]
if requested:
    ports = [p for p in ports if p.device == requested]
if len(ports) != 1:
    raise SystemExit("Expected exactly one Stage 2 CDC endpoint")
with serial.Serial(ports[0].device, 115200, timeout=0.35, write_timeout=3) as port:
    port.write(b"\r")
    port.flush()
    before = port.read_until(b"console:/ $ ", 131072)
    if b"console:/ $ " not in before:
        raise SystemExit("No Android console prompt on the Stage 2 CDC endpoint")
    port.write(b"/system/bin/reboot bootloader\r")
    port.flush()
    until = time.monotonic() + 12
    response = bytearray(before)
    while time.monotonic() < until:
        try:
            response.extend(port.read(8192))
        except (OSError, serial.SerialException):
            break
    destination.write_bytes(response)
