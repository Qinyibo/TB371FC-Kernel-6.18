#!/bin/bash
set -euo pipefail
base=/hy-tmp/tb371fc-soong-23.0
cd "$base/matched"
ninja=prebuilts/build-tools/linux-x86/bin/ninja
graph=out/venus-diagnostic/combined-lineage_arm64_bvN4.ninja
target=external.v4l2_codec2-com.android.hardware.media.c2.v4l2
"$ninja" -f "$graph" -w dupbuild=warn -t graph "$target" > "$base/codec2-apex-graph.dot" 2>"$base/codec2-apex-graph-warnings.log"
python3 - "$base" <<'PY'
import pathlib,re,sys
base=pathlib.Path(sys.argv[1])
warnings=(base/"codec2-apex-graph-warnings.log").read_text().splitlines()
graph=(base/"codec2-apex-graph.dot").read_text()
for warning in warnings:
    match=re.fullmatch(r"ninja: warning: multiple rules generate (.+)\. builds involving this target will not be correct; continuing anyway \[-w dupbuild=warn\]",warning)
    if not match or not match[1].endswith("/dex_bootjars/android_common/fake/encoded-dex/prebuilt_apache-xml.jar") or match[1] in graph:
        sys.exit(warning)
print("Codec2 APEX graph excludes the duplicate boot JAR.")
PY
"$ninja" -f "$graph" -w dupbuild=warn -j10 "$target"
find out/venus-diagnostic -type f -name 'com.android.hardware.media.c2.v4l2.apex' -exec sha256sum {} +
