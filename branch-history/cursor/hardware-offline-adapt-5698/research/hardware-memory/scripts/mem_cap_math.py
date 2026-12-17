#!/usr/bin/env python3
"""Smallest cap check around the test-146 boundary. Does not restore 8 GiB."""

SUCCESS_MIB = 4608
SUCCESS_END = 0x1CDBF8FFF
# test-146 最后一块安全写入的结束地址（不含）。不是“下一页已证实损坏”。
BOUNDARY = 0x1D3418000
MIB = 1024 * 1024


def end_inclusive(mib: int) -> int:
    if mib < SUCCESS_MIB:
        raise SystemExit(f"refuse: {mib} is below the success cap")
    if mib > 4697:
        raise SystemExit(
            f"refuse: {mib} is above the first bisect step. Do not restore full RAM."
        )
    return SUCCESS_END + (mib - SUCCESS_MIB) * MIB


def main() -> None:
    low = end_inclusive(4696)
    high = end_inclusive(4697)
    if not low < BOUNDARY < high:
        raise SystemExit("bisect does not straddle the logged boundary")
    if high - BOUNDARY >= MIB:
        raise SystemExit("4697M reaches more than 1 MiB past the boundary")
    try:
        end_inclusive(8192)
    except SystemExit:
        pass
    else:
        raise SystemExit("8 GiB cap was accepted")
    print(f"success_end=0x{SUCCESS_END:x}")
    print(f"logged_boundary=0x{BOUNDARY:x}")
    print(f"mem_4696M_end=0x{low:x} below_boundary_by={BOUNDARY - low}")
    print(f"mem_4697M_end=0x{high:x} above_boundary_by={high - BOUNDARY}")
    print("apply=NO")
    print("note=copy the recovery, keep every other cmdline token, try 4696M before 4697M")
    print("MEM_CAP_MATH_OK")


if __name__ == "__main__":
    main()
