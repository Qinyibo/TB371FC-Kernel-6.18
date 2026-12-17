#!/usr/bin/env bash
set -eo pipefail

if [[ $# -lt 1 || $# -gt 2 || (${2:-} != "" && ${2:-} != --generated-ninja) ]]; then
    echo "Usage: $0 SOONG_WORKSPACE [--generated-ninja]" >&2
    exit 2
fi

cd "$1"
target=external.v4l2_codec2-com.android.hardware.media.c2.v4l2
product=device/phh/treble/lineage_arm64_bvN4.mk
jdk="$PWD/prebuilts/jdk/jdk21/linux-x86"
test -f "$product"
test -x "$jdk/bin/javac"

export OUT_DIR=out/venus-diagnostic
mkdir -p "$OUT_DIR"
exec 9>"$OUT_DIR/product-config.lock"
flock -n 9

if [[ ${2:-} == --generated-ninja ]]; then
    export JAVA_HOME="$jdk"
    export PATH="$JAVA_HOME/bin:$PATH"
    ninja=prebuilts/build-tools/linux-x86/bin/ninja
    graph="$OUT_DIR/combined-lineage_arm64_bvN4.ninja"
    duplicate="$OUT_DIR/soong/.intermediates/build/soong/dex_bootjars/android_common/fake/encoded-dex/prebuilt_apache-xml.jar"
    expected="ninja: warning: multiple rules generate $duplicate. builds involving this target will not be correct; continuing anyway [-w dupbuild=warn]"
    target_graph="$OUT_DIR/venus-apex.dot"
    warnings="$OUT_DIR/venus-apex-ninja-warnings.txt"
    "$ninja" -f "$graph" -w dupbuild=warn -t graph "$target" > "$target_graph" 2> "$warnings"
    if grep -Fxv -- "$expected" "$warnings" || grep -Fq -- "$duplicate" "$target_graph"; then
        echo "Unexpected duplicate rule in the scoped Venus Ninja build" >&2
        exit 1
    fi
    "$ninja" -f "$graph" -w dupbuild=warn -j10 "$target"
    exit
fi

original=$(mktemp "$OUT_DIR/product.XXXXXX")
cp -p "$product" "$original"
restore_product() {
    cp -p "$original" "$product"
    rm -f "$original"
}
trap restore_product EXIT

# Keep the shared team definitions used by the HAL build files.
cat >> "$product" <<'PRODUCT_SCOPE'

PRODUCT_SOURCE_ROOT_DIRS += \
    -packages/modules/Virtualization/ \
    -packages/services/Car/ \
    packages/services/Car/teams/ \
    -packages/apps/ \
    -cts/tests/ \
    -cts/hostsidetests/ \
    -frameworks/base/api/ApiDocs.bp
PRODUCT_SCOPE
export OVERRIDE_ANDROID_JAVA_HOME="$jdk"
export ALLOW_MISSING_DEPENDENCIES=true
export WITH_DEXPREOPT=false
export SOONG_ONLY=true
source build/envsetup.sh
lunch lineage_arm64_bvN4-bp2a-userdebug
m -j8 "$target"
