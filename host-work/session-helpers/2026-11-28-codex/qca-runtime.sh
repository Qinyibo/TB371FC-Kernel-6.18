set -euo pipefail
repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
base=${TB371FC_WLAN_BUILD_ROOT:-/var/tmp/tb371fc-adreno-20261128-ubuntu}
export PATH=/usr/lib/llvm-21/bin:$PATH
name=${1:?specify a suffix}
fw=${2:?specify verified firmware directory}
shift 2
stage=$base/wlan-$name
tools=$base/wlan-tools
python3 "$repo/scripts/build-tb371fc-qca6390-runtime.py" "$base/m2-adreno" "$fw" "$stage" "$@"
cd "$stage"
lib=test/wlan/lib
mkdir -p "$lib"
install -m 0755 /usr/aarch64-linux-gnu/lib/ld-linux-aarch64.so.1 "$lib"
cp -L -- /usr/aarch64-linux-gnu/lib/{libc.so.6,libm.so.6} "$lib/"
cp -L -- "$tools"/usr/lib/aarch64-linux-gnu/{libnl-3.so.200,libnl-genl-3.so.200} "$lib/"
install -m 0755 "$tools"/usr/sbin/iw test/wlan/iw
regdb=$tools/lib/firmware/regulatory.db
install -m 0644 "$regdb" lib/firmware/regulatory.db
install -m 0644 "$regdb.p7s" lib/firmware/regulatory.db.p7s
find lib test -type f -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
mv -- SHA256SUMS test/wlan/SHA256SUMS
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -cf - lib test |
    gzip -n -9 > "$base/wlan-$name.tar.gz"
sha256sum "$base/wlan-$name.tar.gz"
