import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


source = Path(sys.argv[1]).read_text()
for mode in ("one", "absent", "ambiguous"):
    with tempfile.TemporaryDirectory(prefix=f"diag-{mode}-") as staging:
        root = Path(staging)
        for dirname in ("dev", "proc", "sys/class/udc", "sys/class/tty/ttyGS0",
                        "sys/devices/system/cpu", "sys/kernel/config"):
            (root / dirname).mkdir(parents=True, exist_ok=True)
        (root / "sys/class/tty/ttyGS0/dev").write_text("240:0\n")
        (root / "sys/devices/system/cpu/online").write_text("0-7\n")
        (root / "proc/partitions").write_text("mock partitions\n")
        names = ["a600000.usb"] if mode == "one" else []
        if mode == "ambiguous":
            names = ["a600000.usb", "a600000.duplicate"]
        for name in names + ["a800000.secondary"]:
            node = root / "sys/class/udc" / name
            node.mkdir()
            (node / "state").write_text("configured\n")

        fake = root / "busybox"
        fake.write_text("""#!/bin/sh
cmd=$1
shift
case "$cmd" in
    mount) exit 0 ;;
    sleep) exec /usr/bin/sleep 0.01 ;;
    mknod) exec /usr/bin/ln -s /dev/null "$3" ;;
    timeout)
        if [ -e "$FIXTURE/first-serial-attempt" ]; then
            exec /usr/bin/cat "$FIXTURE/dev/tb371fc-report"
        fi
        : > "$FIXTURE/first-serial-attempt"
        exit 124
        ;;
    dmesg) printf 'dwc3 mock line\n' ;;
    mkdir|ln|uname|cat|grep|tail) exec "/usr/bin/$cmd" "$@" ;;
    *) exit 127 ;;
esac
""")
        fake.chmod(0o755)
        adjusted = source.replace("/bin/busybox", str(fake))
        adjusted = re.sub(r"""(?<![\w/])/(?:dev|sys|proc)(?=/|[\s"'])""",
                          lambda match: str(root) + match[0], adjusted)
        entry = root / "init"
        entry.write_text(adjusted)
        try:
            subprocess.run(["/bin/dash", str(entry)], capture_output=True, timeout=1.1,
                           env={**os.environ, "FIXTURE": str(root)}, check=True)
        except subprocess.TimeoutExpired as exc:
            output = (exc.stdout or b"").decode()
        else:
            raise AssertionError("init exited instead of remaining alive")
        log = (root / "dev/kmsg").read_text()
        gadget = root / "sys/kernel/config/usb_gadget/tb371fc-diag"
        if mode == "one":
            assert (gadget / "UDC").read_text().strip() == "a600000.usb"
            assert (gadget / "configs/c.1/acm.usb0").is_symlink()
            assert "TB371FC-LINUX618-DIAG END" in output, output
            assert "online CPUs: 0-7" in output, repr(output[:600])
            assert "mock partitions" in output
            assert "dwc3 mock line" in output
        else:
            assert not gadget.exists()
            assert ("did not register" if mode == "absent" else "more than one") in log
        print(f"PASS: {mode} primary UDC, device files and mounts mocked")
