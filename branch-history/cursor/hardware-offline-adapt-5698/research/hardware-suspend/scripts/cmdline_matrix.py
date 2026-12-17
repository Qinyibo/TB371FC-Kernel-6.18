#!/usr/bin/env python3
"""Print the next single-token cmdline. Never drops mem=4608M or the watchdog."""

from __future__ import annotations

import sys

PROTECTED = (
    "mem=4608M",
    "console=ttyGS0",
    "qcom_wdt.arm_at_probe=1",
)

# 一次只删队列里的第一个仍存在的标记。trace_event= 整段算一个标记。
EXACT = (
    "cpuidle.off=1",
    "cpufreq.off=1",
    "nohz=off",
    "clk_ignore_unused",
    "csdlock_debug=1",
    "trace_buf_size=32K",
)


def tokens_of(cmdline: str) -> list[str]:
    return [tok for tok in cmdline.split() if tok]


def next_removal(tokens: list[str]) -> str | None:
    for item in EXACT:
        if item in tokens:
            return item
    for tok in tokens:
        if tok.startswith("trace_event="):
            return tok
    return None


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: cmdline_matrix.py '<cmdline>'")
    tokens = tokens_of(sys.argv[1])
    for need in PROTECTED:
        if need not in tokens:
            raise SystemExit(f"refuse: protected token missing: {need}")
    present = [item for item in EXACT if item in tokens]
    present.extend(tok for tok in tokens if tok.startswith("trace_event="))
    print("present=" + ",".join(present))
    victim = next_removal(tokens)
    if victim is None:
        print("next=NONE")
        print("cmdline=" + " ".join(tokens))
        return
    updated = [tok for tok in tokens if tok != victim]
    for need in PROTECTED:
        if need not in updated:
            raise SystemExit("refuse: protection was dropped")
    if "mem=" in " ".join(updated) and "mem=4608M" not in updated:
        raise SystemExit("refuse: mem= changed")
    print("remove=" + victim)
    print("cmdline=" + " ".join(updated))


if __name__ == "__main__":
    main()
