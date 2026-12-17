#!/usr/bin/env python3
"""Check the 60/120 Hz porch arithmetic. No device access."""

CLOCK_KHZ = 858540
HTOTAL = 3490
V_60 = 4100
V_120 = 2050


def hz(vtotal: int) -> float:
    return (CLOCK_KHZ * 1000) / (HTOTAL * vtotal)


def main() -> None:
    h60 = hz(V_60)
    h120 = hz(V_120)
    if abs(h60 - 60.0) > 0.01:
        raise SystemExit(f"60Hz math off: {h60}")
    if abs(h120 - 120.0) > 0.01:
        raise SystemExit(f"120Hz math off: {h120}")
    if abs(h120 / h60 - 2.0) > 0.0001:
        raise SystemExit("120 is not double 60 at the same clock")
    # OEM Tianma porch: vdisplay 1840, vfp 0x1a, vsw 2, vbp 0xb6.
    oem_vtotal = 1840 + 0x1A + 2 + 0xB6
    if oem_vtotal != 2050:
        raise SystemExit(f"OEM vtotal {oem_vtotal} != 2050")
    # test-123 60Hz: vfp = 3916-1840, vsw = 2, vbp = 4100-3918.
    if (3916 - 1840) + 2 + (4100 - 3918) != 4100 - 1840:
        raise SystemExit("60Hz porch does not close")
    print(f"hz60={h60:.6f} hz120={h120:.6f} oem_vtotal={oem_vtotal}")
    print("REFRESH_MATH_OK")


if __name__ == "__main__":
    main()
