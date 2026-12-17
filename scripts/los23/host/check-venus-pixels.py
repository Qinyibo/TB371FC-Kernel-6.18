#!/usr/bin/env python3
"""Compare cropped I420 frames from VenusMediaCodecProbe against FFmpeg."""

import argparse
import re
import subprocess
from pathlib import Path


def ffmpeg(*args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", *args],
                          check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="source video used to create the Annex B stream")
    parser.add_argument("packet_info", type=Path, help="Annex B .info file, with PTS in microseconds")
    parser.add_argument("probe_log", type=Path)
    parser.add_argument("capture", type=Path, help="probe's tightly packed I420 output")
    parser.add_argument("width", type=int)
    parser.add_argument("height", type=int)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if min(args.width, args.height) <= 0 or (args.width | args.height) & 1:
        parser.error("expected positive, even dimensions")
    rows = [line.split() for line in args.packet_info.read_text().splitlines()]
    timestamps = sorted(int(pts) for _, flags, pts in rows if not int(flags) & 128)
    if len(set(timestamps)) != len(timestamps):
        parser.error("source PTS values must be unique")
    by_timestamp = {pts: index for index, pts in enumerate(timestamps)}
    frames = re.findall(r"^FRAME (\d+) (-?\d+)$", args.probe_log.read_text(), re.MULTILINE)
    captured_pts = [int(pts) for _, pts in frames]
    if (not frames or [int(n) for n, _ in frames] != list(range(len(frames)))
            or len(set(captured_pts)) != len(frames)):
        parser.error("expected a contiguous frame manifest with unique PTS values")
    if any(pts not in by_timestamp for pts in captured_pts):
        parser.error("probe reported PTS absent from the source")
    indices = [by_timestamp[pts] for pts in captured_pts]
    frame_size = args.width * args.height * 3 // 2
    if args.capture.stat().st_size != frame_size * len(frames):
        parser.error("I420 file length does not match the frame manifest")
    args.output.mkdir(parents=True, exist_ok=True)
    reference = (args.output / "reference.i420").resolve()
    capture = args.capture.resolve()
    if indices != sorted(indices):
        print(f"Out-of-order output indices: {indices}")
        capture = (args.output / "capture-in-presentation-order.i420").resolve()
        with args.capture.open("rb") as original, capture.open("wb") as ordered:
            for frame in sorted(range(len(indices)), key=indices.__getitem__):
                original.seek(frame_size * frame)
                ordered.write(original.read(frame_size))
        indices.sort()
    selector = "+".join(f"eq(n,{n})" for n in indices)
    ffmpeg("-y", "-hwaccel", "none", "-i", str(args.input), "-vf", f"select='{selector}'",
           "-fps_mode", "passthrough", "-frames:v", str(len(frames)), "-pix_fmt", "yuv420p",
           "-f", "rawvideo", str(reference))
    if reference.stat().st_size != frame_size * len(frames):
        parser.error("FFmpeg reference frame size or count differs")
    raw = ["-f", "rawvideo", "-pixel_format", "yuv420p",
           "-video_size", f"{args.width}x{args.height}"]
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", *raw, "-i", str(capture),
         *raw, "-i", str(reference), "-filter_complex",
         "[0:v]split[a][b];[1:v]split[c][d];[a][c]psnr=stats_file=psnr.txt[p];"
         "[b][d]ssim=stats_file=ssim.txt[s]", "-map", "[p]", "-map", "[s]", "-f", "null", "-"],
        cwd=args.output, check=True)
    print(f"Compared {len(frames)} frames by PTS, source indices {indices}")
    omitted = sorted(set(range(indices[-1] + 1)) - set(indices))
    print(f"Missing source indices through the last captured frame: {omitted}")


if __name__ == "__main__":
    main()
