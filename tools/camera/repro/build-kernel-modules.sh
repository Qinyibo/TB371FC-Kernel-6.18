#!/usr/bin/env bash
# Build only. Exact kernel output and symbol CRCs are required; never loads modules.
set -euo pipefail
if [[ $# -ne 2 ]]; then
  echo "Usage: $0 PREPARED_KERNEL_OUT OUTPUT_DIR" >&2; exit 2
fi
: "${ARCH:=arm64}" "${LLVM:=1}"
camera="$(cd "$(dirname "$0")/.." && pwd)"
kdir="$(cd "$1" && pwd)"
test -s "$kdir/Module.symvers" && test -f "$kdir/include/generated/autoconf.h" ||
  { echo "Need a fully built, matching kernel (not just modules_prepare)" >&2; exit 3; }
mkdir -p "$2"; out="$(cd "$2" && pwd)"
w="$(mktemp -d)"; trap 'rm -rf -- "$w"' EXIT
overlay_header() {
  dtc -@ -I dts -O dtb -o "$w/overlay.dtbo" "$1"
  python3 - "$w/overlay.dtbo" "$2" "$3" <<'PY'
import sys
from pathlib import Path
p, sym, out = sys.argv[1:]
b = Path(p).read_bytes()
lines = [", ".join(f"0x{c:02x}" for c in b[i:i+12]) for i in range(0, len(b), 12)]
Path(out).write_text("static const unsigned char " + sym + "[] __aligned(8) = {\n" +
                     "".join("    " + line + ",\n" for line in lines) + "};\n")
PY
}
one() {
  local src="$1" name="$2" d="$w/$2"
  mkdir "$d"
  cp "$src" "$d/$name.c"
  printf 'obj-m := %s.o\n' "$name" > "$d/Makefile"
  if [[ $# == 5 ]]; then
    overlay_header "$3" "$4" "$d/$5"
  fi
  # Kernel Media imports may come from separately built modules; if needed,
  # set KBUILD_EXTRA_SYMBOLS to their exact Module.symvers, never suppress MODPOST.
  make -C "$kdir" M="$d" ARCH="$ARCH" LLVM="$LLVM" modules
  cp "$d/$name.ko" "$out/"
}
front="$camera/kernel/hi1339"
rear="$camera/rear-focus/stock-ldoc7"
one "$camera/kernel/s5k4h7/s5k4h7.c" s5k4h7
one "$front/hi1339-id.c" hi1339-id
one "$front/hi1339-raw.c" hi1339-raw
one "$front/hi1339-live-test.c" hi1339-live-test
one "$front/tb371fc-cci1-only.c" tb371fc-cci1-only "$front/cci1-controller-only.dts" cci1_dtbo cci1-fixed-dtbo.h
one "$front/hi1339-rails-ok.c" hi1339-rails-ok "$front/hi1339-rails-ok.dts" fixed_dtbo fixed-dtbo.h
one "$front/tb371fc-hi1339-live-raw.c" tb371fc-hi1339-live-raw "$front/raw-graph.dts" fixed_dtbo fixed-dtbo.h
one "$rear/tb371fc_gt9772.c" tb371fc_gt9772 "$rear/af.dts" af_dtbo af-dtbo.h
(cd "$out" && sha256sum s5k4h7.ko hi1339-*.ko tb371fc-cci1-only.ko tb371fc-hi1339-live-raw.ko tb371fc_gt9772.ko > MODULE-SHA256SUMS)
