#!/usr/bin/env bash
# Run from the Android root after generating this product's current build graph.
set -euo pipefail
board=device/lenovo/tb371fc/sepolicy
export OUT_DIR=out
host=$OUT_DIR/host/linux-x86/bin
product=$OUT_DIR/target/product/tb371fc
policy=$product/vendor/etc/selinux
export PATH="$PWD/prebuilts/build-tools/linux-x86/bin:$PWD/prebuilts/jdk/jdk21/linux-x86/bin:$PATH"

python3 - "$OUT_DIR/soong/soong.tb371fc.variables" <<'PY'
import json, sys
with open(sys.argv[1]) as f:
    config = json.load(f)
if not config["Debuggable"]:
    sys.exit("requires the tb371fc userdebug graph")
if not config["BuildingVendorImage"] or config["SelinuxIgnoreNeverallows"]:
    sys.exit("regenerate the graph with vendor enabled and neverallows enforced")
if "device/lenovo/tb371fc/sepolicy/vendor" not in config["BoardVendorSepolicyDirs"]:
    sys.exit("board vendor policy missing from Soong inputs")
PY

prebuilts/build-tools/linux-x86/bin/ninja -j4 -f "$OUT_DIR/combined-tb371fc.ninja" \
    vendor_sepolicy.cil vendor_file_contexts vendor_file_contexts_test \
    precompiled_sepolicy sepolicy_neverallows checkfc sepolicy-analyze

"$host/checkfc" -t "$board/vendor/file_contexts" "$board/file_contexts_test"
"$host/checkfc" "$policy/precompiled_sepolicy" "$policy/vendor_file_contexts"
permissive=$("$host/sepolicy-analyze" "$policy/precompiled_sepolicy" permissive)
if [[ -n "$permissive" && "$permissive" != su ]]; then
    echo "Unexpected permissive domains: $permissive" >&2
    exit 1
fi
echo "Permissive domains in compiled policy: $permissive"

python3 - "$board/vendor" "$policy" <<'PY'
from pathlib import Path
import re
import sys

src, out = map(Path, sys.argv[1:])
def fields(path):
    for line in path.read_text().splitlines():
        words = line.partition("#")[0].split()
        if words:
            yield tuple(words)

fc = set(fields(out / "vendor_file_contexts"))
rules = set(fields(src / "file_contexts"))
if not rules or not rules <= fc:
    sys.exit(f"missing board file contexts: {sorted(rules - fc)}")
cil = (out / "vendor_sepolicy.cil").read_text()
nodes = set(re.findall(r'^\(genfscon sysfs "([^"]+)" \(u object_r (\w+) ', cil, re.M))
expected = {(path, label.split(":")[2])
            for kind, fs, path, label in fields(src / "genfs_contexts")
            if kind == "genfscon" and fs == "sysfs"}
if not expected or not expected <= nodes:
    sys.exit(f"missing board sysfs labels: {sorted(expected - nodes)}")
for domain, name in [("power", "cpu_floor"), ("power", "gpu_floor"), ("light", "brightness")]:
    grant = f"(allow hal_{domain}_default vendor_tb_{name} (file ("
    if not any(line.startswith(grant) and "write" in line[len(grant):].rstrip(")").split()
               for line in cil.splitlines()):
        sys.exit(f"missing write permission: {domain} -> {name}")
print(f"verified board entries: {len(rules)} file contexts, {len(expected)} sysfs labels")
PY
sha256sum "$policy/vendor_sepolicy.cil" "$policy/vendor_file_contexts" "$policy/precompiled_sepolicy"
