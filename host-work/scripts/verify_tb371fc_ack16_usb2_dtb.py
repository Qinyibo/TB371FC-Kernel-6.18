from pathlib import Path
import runpy
import sys


helpers = runpy.run_path(str(Path(__file__).with_name("audit_tb371fc_storage_fdt.py")))
cells, strings = helpers["cells"], helpers["string_list"]
base, candidate, stock2, stock7 = [helpers["load_tree"](Path(path)) for path in sys.argv[1:]]


def unique_path(tree, suffix):
    path, = (path for path in tree if path.endswith("/" + suffix))
    return path


def ref(tree, source, prop):
    phandle, = cells(source[prop])
    path, = (
        path for path, props in tree.items()
        if "phandle" in props and cells(props["phandle"]) == [phandle]
    )
    return path, tree[path]


wrapper_path = unique_path(candidate, "usb@a6f8800")
core_path = wrapper_path + "/usb@a600000"
phy_path = unique_path(candidate, "phy@88e3000")
wrapper, core, phy = candidate[wrapper_path], candidate[core_path], candidate[phy_path]
assert strings(base[wrapper_path]["status"]) == ["disabled"]
assert strings(base[phy_path]["status"]) == ["disabled"]
assert strings(wrapper["status"]) == strings(phy["status"]) == ["okay"]
assert "qcom,select-utmi-as-pipe-clk" in wrapper
assert strings(core["dr_mode"]) == ["peripheral"]
assert strings(core["maximum-speed"]) == ["high-speed"]
assert strings(core["phy-names"]) == ["usb2-phy"]
assert ref(candidate, core, "phys")[0] == phy_path
assert "usb-role-switch" not in core
for suffix in ("phy@88e8000", "usb@a8f8800", "ufshc@1d84000"):
    assert strings(candidate[unique_path(candidate, suffix)]["status"]) == ["disabled"]
print("PASS: base USB disabled, USB2 peripheral DTB has one PHY and no role switch; UFS and USB3 stay disabled")

rails = (
    ("vdd-supply", "vdda-pll-supply", "ldo5", 880000),
    ("vdda18-supply", "vdda18-supply", "ldo12", 1800000),
    ("vdda33-supply", "vdda33-supply", "ldo2", 3072000),
)
for stock in (stock2, stock7):
    stock_phy = stock[unique_path(stock, "hsphy@88e3000")]
    for old_prop, new_prop, ldo, voltage in rails:
        old_path, old_rail = ref(stock, stock_phy, old_prop)
        new_path, new_rail = ref(candidate, phy, new_prop)
        assert old_path.endswith("/regulator-pm8150-" + ldo.replace("ldo", "l"))
        assert new_path.endswith("/" + ldo)
        assert strings(candidate[new_path.rsplit("/", 1)[0]]["qcom,pmic-id"]) == ["a"]
        for key in ("regulator-min-microvolt", "regulator-max-microvolt"):
            assert cells(old_rail[key]) == cells(new_rail[key]) == [voltage]
print("PASS: L5/L12/L2 PM8150 rail identities and voltages match both R5 DTBO variants")
