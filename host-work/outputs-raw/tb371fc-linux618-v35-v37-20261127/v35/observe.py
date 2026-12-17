from pathlib import Path
import glob
import os
import subprocess
import termios
import time
import tty

run = Path(__file__).parent
tool = Path.home() / "Documents/Codex/TB371FC-ColorOS14-Port/tools/fastboot"
adb = tool.with_name("adb")
baseline = set(glob.glob("/dev/cu.usbmodem*"))
start = time.monotonic()
ports = {}
seen = b""
last = None
triggered = False
last_report_count = 0
seen_trace = set()

def say(msg):
    line = f"{time.monotonic() - start:7.3f} {msg}"
    timeline.write(line + "\n")
    timeline.flush()
    print(line, flush=True)

with (run / "v35-timeline.txt").open("w") as timeline, (run / "v35-cdc-acm.log").open("wb") as output:
    boot = subprocess.run([tool, "-s", "HA1YBASN", "reboot", "recovery"], capture_output=True, timeout=7)
    (run / "v35-reboot-recovery.txt").write_bytes(boot.stdout + boot.stderr)
    boot.check_returncode()
    say("fastboot reboot recovery accepted")
    next_usb = 0
    try:
        while time.monotonic() - start < 150:
            available = set(glob.glob("/dev/cu.usbmodem*")) - baseline
            for name in list(ports):
                if name not in available:
                    os.close(ports.pop(name))
                    say(f"CDC disconnected: {name}")
            for name in sorted(available):
                if name not in ports:
                    try:
                        fd = os.open(name, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
                        tty.setraw(fd)
                        config = termios.tcgetattr(fd)
                        config[4] = termios.B115200
                        config[5] = termios.B115200
                        termios.tcsetattr(fd, termios.TCSANOW, config)
                    except OSError as e:
                        if 'fd' in locals():
                            try:
                                os.close(fd)
                            except OSError:
                                pass
                            del fd
                        say(f"CDC open failed: {name} {e.errno}")
                        continue
                    ports[name] = fd
                    del fd
                    say(f"CDC opened: {name}")
            for name, fd in list(ports.items()):
                try:
                    chunk = os.read(fd, 65536)
                except BlockingIOError:
                    continue
                except OSError:
                    os.close(ports.pop(name))
                    say(f"CDC stream ended: {name}")
                    continue
                if chunk:
                    output.write(chunk)
                    output.flush()
                    seen += chunk
                    if not triggered and b"6.18 handoff ready: waiting for one host trigger" in seen:
                        if b"online CPUs: 0\r\n" not in seen:
                            say("R108 CPU0-only state unconfirmed; withheld trigger")
                            raise SystemExit(1)
                        token = b"TB371FC-LINUX618\n"
                        if os.write(fd, token) != len(token):
                            raise RuntimeError("Failed sending complete host trigger")
                        triggered = True
                        say("sent one Linux 6.18 handoff trigger")
                    report_count = seen.count(b"TB371FC-R108-STAGE1 END")
                    if report_count != last_report_count:
                        say(f"R108 report {report_count}")
                        last_report_count = report_count
                    for line in seen.splitlines():
                        if (b"6.18 kexec -e " in line and
                                (b"invoking:" in line or b"returned:" in line) and
                                line not in seen_trace):
                            say(line.decode(errors="replace"))
                            seen_trace.add(line)
                    if b"TB371FC-LINUX618-DIAG END" in seen:
                        say("received complete Linux 6.18 diagnostic report")
                        raise SystemExit(0)
            now = time.monotonic()
            if now >= next_usb:
                data = subprocess.check_output(["ioreg", "-p", "IOUSB", "-l", "-w0"], text=True, timeout=4)
                state = tuple(sorted({line.strip() for line in data.splitlines()
                                      if "TB371FC-" in line or "HA1YBASN" in line}))
                if state != last:
                    (run / "v35-usb-last.txt").write_text(data)
                    say("USB identity: " + " | ".join(state))
                    last = state
                next_usb = now + 1
            time.sleep(.13)
        say("no complete Linux 6.18 diagnostic report in observation window")
    finally:
        for fd in ports.values():
            os.close(fd)
