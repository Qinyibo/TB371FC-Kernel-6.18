from pathlib import Path

project = Path(__file__).parent / "TB371FC-Kernel-Evolution-GPU"
patch = project / "patches/prototype/0003-arm64-dts-tb371fc-add-qca6390-pcie0-variant.patch"
data = patch.read_text(encoding="utf-8")
start = data.index("@@ -0,0 +1,96 @@")
old = data[start:].splitlines()[1:]
assert len(old) == 96 and old[1].startswith("+#include ")
root = "arch/arm64/boot/dts/qcom/sm8250-lenovo-tb371fc"
wlan_include = "sm8250-lenovo-tb371fc-qca6390.dtsi"
header = data[:start]
variant = "\n".join([old[0], old[1], f'+#include "{wlan_include}"'])
shared = "\n".join([old[0], *old[2:]])
patch.write_text(
    f"{header}@@ -0,0 +1,3 @@\n{variant}\n"
    f"diff --git a/{root}-qca6390.dtsi b/{root}-qca6390.dtsi\n"
    f"new file mode 100644\n--- /dev/null\n+++ b/{root}-qca6390.dtsi\n"
    f"@@ -0,0 +1,95 @@\n{shared}\n", encoding="utf-8", newline="\n"
)
