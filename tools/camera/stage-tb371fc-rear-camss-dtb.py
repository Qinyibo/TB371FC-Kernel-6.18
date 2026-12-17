#!/usr/bin/env python3
"""Enable CAMSS for the verified TB371FC rear-ID-only tree. Never flash."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work) / "stage.dtb"
        shutil.copyfile(a.baseline, tmp)
        def get(n, k, t="s"):
            return subprocess.check_output(
                ("fdtget", "-t", t, str(tmp), n, k), text=True).strip()
        def put(n, k, t, v):
            subprocess.run(("fdtput", "-t", t, str(tmp), n, k, v), check=True)
        assert "lenovo,tb371fc" in get("/", "compatible").split()
        soc = "/soc@0"
        cam = soc + "/camss@ac6a000"
        cci = soc + "/cci@ac4f000"
        sensor = cci + "/i2c-bus@0/camera@10"
        assert get(cam, "status") == "disabled"
        assert get(cci, "status") == "okay"
        assert get(soc + "/cci@ac50000", "status") == "disabled"
        assert get(soc + "/clock-controller@ad00000", "status") == "okay"
        assert get(sensor, "compatible") == "samsung,s5k4h7"
        src = sensor + "/port/endpoint"
        phy = cam + "/ports/port@0/endpoint"
        assert get(src, "remote-endpoint", "x") == get(phy, "phandle", "x")
        assert get(phy, "remote-endpoint", "x") == get(src, "phandle", "x")
        for prop, ldo, uv in (("vdda-phy-supply", "ldo5", 880000),
                              ("vdda-pll-supply", "ldo9", 1200000)):
            rail = soc + "/rsc@18200000/regulators-0/" + ldo
            for bound in ("min", "max"):
                assert int(get(rail, f"regulator-{bound}-microvolt", "x"), 16) == uv
            put(cam, prop, "x", get(rail, "phandle", "x"))
        put(cam, "status", "s", "okay")
        result = tmp.read_bytes()
    with a.output.open("xb") as f:
        f.write(result)
    print("OFFLINE_REAR_CAMSS_ONLY", hashlib.sha256(result).hexdigest())

if __name__ == "__main__":
    main()
