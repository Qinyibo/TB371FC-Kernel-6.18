"""Save compact CDC excerpts for the repository and local handoff."""

from pathlib import Path
import re


workspace = Path(__file__).resolve().parent.parent
outputs = workspace / "outputs" / "tb371fc-m2-tianma"
repository = workspace / "work" / "TB371FC-Kernel-Evolution"
evidence = repository / "host-work" / "outputs-raw" / "tb371fc-linux618-tianma-20261128"
evidence.mkdir(parents=True, exist_ok=True)


def selected(filename, pattern):
    data = filename.read_bytes()
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return [line.rstrip() for line in data.decode(encoding, errors="replace").splitlines()
            if re.search(pattern, line)]


preflight = "\n".join(selected(
    outputs / "baseline-host.log", r"^ADB preflight|^\{'product'|^(Sending|Writing) 'recovery_a'|^Rebooting into recovery"
)) + "\n"
(evidence / "preflight.log").write_text(preflight, encoding="utf-8", newline="\n")
all_lines = [preflight, ""]
for run in ("display", "display-r3", "display-r3-repeat", "display-r4", "display-r5"):
    path = outputs / run
    lines = [f"TB371FC Tianma display test: {run}", ""]
    lines.extend(selected(outputs / f"{run}-host.log", r"^\{|^(Sending|Writing) 'recovery_a'|^Baseline PASS|^Loading |^Verified Linux 6.18"))
    report = (path / "stage2-cdc.log").read_text(encoding="utf-8", errors="replace")
    stage2 = report.rsplit("\nTB371FC-LINUX618-DIAG\n", 1)[-1]
    lines.extend(re.findall(r"(?m)^.*(?:online CPUs: 0-7|Attached SCSI disk|hardware watchdog armed|CDC ACM bound to a600000\.usb).*$", stage2))
    ram_ranges = re.findall(r"(?m)^([0-9a-f]+)-([0-9a-f]+) : System RAM$",
                            (path / "iomem.log").read_text(encoding="utf-8"))
    lines.append(f"Observed System RAM: {sum(int(hi, 16) - int(lo, 16) + 1 for lo, hi in ram_ranges)} bytes")
    lines.append("")
    lines.extend(selected(path / "dmesg-final.log", r"insmod .*\.ko|bound ae9[46]000\.dsi|msmdrmfb frame buffer|MSM framebuffer unavailable|MSM fb0|virtual address space"))
    lines.append("")
    display = (path / "display-after-pattern.log").read_text(encoding="utf-8")
    lines.extend(display.split("DRM atomic state", 1)[0].strip().splitlines())
    lines.extend(dict.fromkeys(selected(path / "display-after-pattern.log", r'mode: "2944x1840"|^\s*active=1$|^connector.*DSI|^\s+(pingpong|mixer|dsc)=|dsi_isr')))
    for name in ("pattern", "pattern-retry", "brightness-low", "brightness-high", "brightness-restore"):
        log = path / f"{name}.log"
        if log.exists():
            lines.extend(["", f"CDC {name}"] + log.read_text(encoding="utf-8").strip().splitlines())
    content = "\n".join(lines) + "\n"
    (evidence / f"{run}.log").write_text(content, encoding="utf-8", newline="\n")
    all_lines.extend([content, ""])

(evidence / "candidate.sha256").write_text(
    (outputs / "candidate.sha256").read_text(encoding="utf-8"), encoding="utf-8", newline="\n"
)
(outputs / "device-evidence.log").write_text("\n".join(all_lines), encoding="utf-8", newline="\n")
