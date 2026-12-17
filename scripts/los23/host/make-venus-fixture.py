#!/usr/bin/env python3
"""Extract a single-stream AVC or HEVC MP4 test clip for VenusMediaCodecProbe."""

import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path


def probe(path, entries):
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", entries,
        "-of", "json", str(path),
    ])
    return json.loads(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    source = probe(args.input, "stream=codec_name,time_base,width,height,profile:packet=pts")
    stream, = source["streams"]
    codec = stream["codec_name"]
    suffix = {"h264": ".h264", "hevc": ".hevc"}.get(codec)
    if not suffix or args.output.suffix != suffix:
        parser.error("expected .h264 for AVC or .hevc for HEVC")

    subprocess.run([
        "ffmpeg", "-v", "error", "-nostdin", "-i", str(args.input), "-map", "0:v:0",
        "-c:v", "copy", "-bsf:v", f"{codec}_mp4toannexb", str(args.output),
    ], check=True)
    packets = probe(args.output, "packet=pos,size")["packets"]
    timestamps = source["packets"]
    if len(timestamps) != len(packets):
        parser.error("Annex B parsing changed the number of access units")
    time_base = Fraction(stream["time_base"])
    total = 0
    rows = []
    for original, packet in zip(timestamps, packets):
        size = int(packet["size"])
        if int(packet["pos"]) != total or size <= 0:
            parser.error("Annex B access units do not cover the file in order")
        timestamp = round(int(original["pts"]) * time_base * 1_000_000)
        rows.append(f"{size} 0 {timestamp}\n")
        total += size
    if total != args.output.stat().st_size:
        parser.error("Annex B packet sizes do not sum to the file length")
    args.output.with_suffix(suffix + ".info").write_text("".join(rows))
    print(f'{codec} {stream["profile"]} {stream["width"]}x{stream["height"]} {len(packets)} packets')


if __name__ == "__main__":
    main()
