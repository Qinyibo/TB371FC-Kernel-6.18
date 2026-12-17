#!/usr/bin/env python3
"""Check the Venus hardware path on an already-rooted userdebug build."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("artifacts", type=Path, help="directory containing clips/ and venus.jar")
    p.add_argument("results", type=Path, help="new directory for raw logs and frame hashes")
    p.add_argument("--adb", default="adb")
    p.add_argument("--serial", required=True)
    p.add_argument("--mode", choices=("pixels", "surface", "cycle", "all"), default="all")
    opts = p.parse_args()
    root = opts.artifacts
    opts.results.mkdir()
    adb = [opts.adb, "-s", opts.serial]

    def call(*args):
        return subprocess.check_output([*adb, *args], timeout=90, text=True).strip()

    if call("shell", "getprop ro.product.device") != "tb371fc" or call("shell", "id -u") != "0":
        raise RuntimeError("requires TB371FC with root adbd")
    if call("shell", "getprop sys.boot_completed") != "1":
        raise RuntimeError("device has not completed boot")
    remote = call("shell", "mktemp -d /dev/venus.XXXXXXXX")
    if not re.fullmatch(r"/dev/venus\.[A-Za-z0-9]{8}", remote):
        raise RuntimeError(remote)
    print("RAM workspace", remote, flush=True)

    def shell(command):
        return call("shell", f"cd {remote} && " + command)

    def push(path):
        call("push", str(path), remote + "/")
        if hashlib.sha256(path.read_bytes()).hexdigest() != shell("sha256sum " + path.name).split()[0]:
            raise ValueError(path)

    def probe(tag, args):
        path = opts.results / (tag + ".log")
        cmd = f"cd {remote} && CLASSPATH={remote}/venus.jar app_process /system/bin {args}"
        with path.open("xb") as stream:
            subprocess.run(adb + ["shell", cmd], stdout=stream, stderr=subprocess.STDOUT,
                           check=True, timeout=200)
        return path.read_text(encoding="utf-8")

    def pixels(size, kind, gop):
        test = f"{size}-{kind}-{gop}"
        w, h = map(int, size.split("x"))
        f = root / "clips" / (test + "." + kind)
        info = f.with_suffix(f.suffix + ".info")
        for path in (f, info, f.with_suffix(".mp4")):
            push(path)
        codec = "c2.v4l2." + {"h264": "avc", "hevc": "hevc"}[kind] + ".decoder"
        pix = test + ".sha256"
        log = probe(test, f"VenusMediaCodecProbe {codec} --hash-buffer {f.name} {w} {h} 36 {pix} 36 {test}.mp4")
        if f"PASS component={codec} decoded_frames=36 eos=true" not in log:
            raise ValueError(test + " missing EOS")
        pts = [int(row.split()[2]) for row in info.read_text().splitlines()]
        actual_pts = re.findall(r"^FRAME (\d+) (-?\d+)$", log, re.M)
        if actual_pts != [(str(i), str(t)) for i, t in enumerate(pts)] or len(pts) != 36:
            raise ValueError(test + " wrong timestamps")
        dig = shell("cat " + pix)
        (opts.results / (test + ".digest")).write_text(dig + "\n")
        actual = dig.splitlines()
        expected = [r.split()[-1] for r in f.with_suffix(".hash").read_text().splitlines()
                    if not r.startswith("#")]
        if actual != expected or len(actual) != 36:
            raise ValueError(test + " pixel mismatch")
        print(test, "I420 SHA256 36/36", flush=True)
        shell(f"rm {pix} {f.name} {info.name} {test}.mp4")

    push(root / "venus.jar")
    shell("chmod 0444 venus.jar")
    if opts.mode == "cycle":
        push(root / "clips/seek.mp4")
        key = "getprop init.svc_debug_pid.vendor.tb371fc_codec2"
        pid = shell(key)
        if not pid.isdecimal() or int(pid) < 2:
            raise RuntimeError("no hardware store pid")
        snapshot = ("set -eo pipefail; cat /proc/sys/kernel/random/boot_id; "
                    f"grep -E '^(VmRSS|RssAnon|Threads):' /proc/{pid}/status; "
                    f"ls /proc/{pid}/fd | wc -l; awk '{{print $22}}' /proc/{pid}/stat")
        before = shell(snapshot)
        lines = probe("cycle", "VenusSeek seek.mp4 --cycle").splitlines()
        after = shell(snapshot)
        (opts.results / "resources.log").write_text(f"{pid}\n{before}\n{after}\n")
        if shell(key) != pid or before.splitlines()[-1] != after.splitlines()[-1]:
            raise RuntimeError("hardware store restarted")
        if [s for s in lines if s.startswith("STOP ")] != [f"STOP {n}" for n in range(1, 11)]:
            raise ValueError("missing explicit stop")
        if (lines[-1] != "PASS 10 explicit stops" or
                sum(s.startswith("IMAGE ") for s in lines) != 2400):
            raise ValueError("incomplete repeated Surface playback")
        print(lines[-1], flush=True)
        shell("rm seek.mp4")
    if opts.mode in ("surface", "all"):
        push(root / "clips/seek.mp4")
        lines = probe("seek", "VenusSeek seek.mp4").splitlines()
        images = [line for line in lines if line.startswith("IMAGE ")]
        if lines[-1] != "PASS Surface 240 seek 120 reopen 240" or len(images) != 600:
            raise ValueError("seek or reopen incomplete")
        print(*[line for line in lines if not line.startswith("IMAGE ")], sep="\n", flush=True)
        shell("rm seek.mp4")
    if opts.mode in ("pixels", "all"):
        for size in ("1920x1080", "3840x2160"):
            for kind in ("h264", "hevc"):
                for gop in (36, 1):
                    pixels(size, kind, gop)
    shell("rm venus.jar")
    call("shell", "rmdir " + remote)


if __name__ == "__main__":
    main()
