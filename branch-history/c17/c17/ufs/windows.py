#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Replay real U1D poll windows. Predictions use each observed starting OPP."""
from pathlib import Path
import re
import sys
from analyze import opp

LOW = 37500000
HIGH = 300000000


def evaluate(last, stamp, freq, busy, total):
    eligible = (freq == LOW and 50000 <= total <= 90000 and
                busy <= total and busy * 100 > total * 35)
    contiguous = last is not None and -2000 <= stamp - total - last <= 8000
    up = 35 if eligible and contiguous else 55
    return (stamp if eligible else None), opp(freq, busy, total, up, 5)


def replay(lines):
    last = None
    prev_id = 0
    print('id end_us initial_hz busy_us total_us U1_hz U2_hz')
    for line in lines:
        match = re.search(r'\bSlateWin (\d+) (\d+) (\d+) (\d+) (\d+)', line)
        if not match:
            continue
        seq, stamp, freq, busy, total = map(int, match.groups())
        if seq != prev_id + 1:
            last = None
        prev_id = seq
        last, prediction = evaluate(last, stamp, freq, busy, total)
        print(seq, stamp, freq, busy, total, opp(freq, busy, total, 55, 5), prediction)
    if not prev_id:
        raise ValueError('no SlateWin samples')


def tests():
    last, first = evaluate(None, 60000, LOW, 24000, 60000)
    assert first == LOW and last == 60000
    assert evaluate(last, 120000, LOW, 24000, 60000)[1] == HIGH
    assert evaluate(last, 120000, LOW, 21000, 60000) == (None, LOW)
    assert evaluate(last, 129000, LOW, 24000, 60000)[1] == LOW
    assert evaluate(last, 117000, LOW, 24000, 60000)[1] == LOW
    assert evaluate(last, 101000, LOW, 16000, 40000)[1] == LOW
    assert evaluate(last, 151000, LOW, 36000, 91000)[1] == LOW
    assert evaluate(None, 60000, LOW, 33300, 60000)[1] == HIGH
    for busy in range(0, 60001, 100):
        assert evaluate(last, 120000, HIGH, busy, 60000) == (
            None, opp(HIGH, busy, 60000, 55, 5))


if __name__ == '__main__':
    tests()
    if len(sys.argv) == 2:
        replay(Path(sys.argv[1]).read_text().splitlines())
    elif len(sys.argv) > 2:
        raise SystemExit('usage: windows.py [single-boot-log]')
