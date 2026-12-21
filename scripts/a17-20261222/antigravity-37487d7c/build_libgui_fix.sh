#!/bin/sh
set -eu
umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
U=/var/tmp/role47-01a293b9
L=$U/ubuntu
H=/var/tmp/libgui-hdr-37487d7c
OUT=/mnt/e/TB371FC-Repair-1219/live-1221-01a2965a-r6/sys-hdr10p
mkdir -p "$H" "$OUT"
exec 8>>"$U/.build-lock"
flock -n 8 || exit 41
exec 9>>"$U/graph.lock"
flock -n 9 || exit 42
for f in /proc/[0-9]*/comm; do
    if read -r c < "$f"; then
        case "$c" in ninja|make|clang*|soong_build|chroot|ld.lld|git|unshare|java|javac|kotlinc|nsjail) echo "busy $c"; exit 44;; esac
    fi
done

cat > /tmp/inside_libgui.sh <<'INNER'
#!/bin/bash
set -eu -o pipefail
umask 022
cd /work
export OUT_DIR=out LC_ALL=C.UTF-8 LANG=C.UTF-8 TMPDIR=/tmp
SRC=frameworks/native/libs/gui/Surface.cpp
BAK=/tmp/Surface.cpp.orig.37487d7c
cp -p "$SRC" "$BAK"
restore() {
    rc=$?
    trap - EXIT
    cp -p "$BAK" "$SRC" || true
    rm -f "$BAK" /tmp/gui_wrap.ninja
    echo "LIBGUI_RESTORED=1 BUILD_RC=$rc"
    exit "$rc"
}
trap restore EXIT

python3 - <<'PY'
from pathlib import Path
p = Path('frameworks/native/libs/gui/Surface.cpp')
txt = p.read_text(encoding='utf8')
old = '            igbpInput.isDroppable = maybeSurfaceInput->isDroppable;\n        } else {'
new = (
    '            igbpInput.isDroppable = maybeSurfaceInput->isDroppable;\n'
    '            igbpInput.setHdrMetadata(maybeSurfaceInput->hdrMetadata);\n'
    '            igbpInput.setSurfaceDamage(maybeSurfaceInput->surfaceDamage);\n'
    '            if (maybeSurfaceInput->pictureProfileHandle) {\n'
    '                igbpInput.setPictureProfileHandle(*maybeSurfaceInput->pictureProfileHandle);\n'
    '            }\n'
    '        } else {'
)
assert txt.count(old) == 1, txt.count(old)
p.write_text(txt.replace(old, new, 1), encoding='utf8')
PY
diff -u "$BAK" "$SRC" > /tmp/libgui-wb-hdr-metadata.patch || true
cat > /tmp/gui_wrap.ninja <<'EOF'
pool local_pool
  depth = 8
pool remote_pool
  depth = 8
pool highmem_pool
  depth = 2
pool midmem_pool
  depth = 4
subninja out/soong/build.tb371fc.ninja
EOF
TARGET=out/soong/.intermediates/frameworks/native/libs/gui/libgui/android_arm64_armv8-a_shared/libgui.so
prebuilts/build-tools/linux-x86/bin/ninja -w dupbuild=warn -j10 -f /tmp/gui_wrap.ninja "$TARGET"
ls -la "$TARGET"
sha256sum "$TARGET"
INNER

PARENT=$(readlink /proc/self/ns/mnt)
export U L H PARENT
rc=0
unshare -m --net --propagation private --pid --fork --kill-child /bin/sh -eu -c '
    mount --bind "$L" "$L"
    mount -t proc -o nosuid,nodev,noexec proc "$L/proc"
    exec < /tmp/inside_libgui.sh
    cd "$L"
    pivot_root . mnt
    cd /
    /bin/umount -l /mnt
    exec env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=<WSL_USER_HOME> LANG=C.UTF-8 LC_ALL=C.UTF-8 USER=ui47 LOGNAME=ui47 \
      /usr/sbin/chroot --userspec=1000:1000 --groups=1000 / /usr/bin/setpriv --no-new-privs /bin/bash -s
' > "$H/build.log" 2>&1 || rc=$?
tail -40 "$H/build.log"
cp "$H/build.log" "$OUT/libgui-build.log"
test "$rc" = 0 || exit "$rc"
cp "$L/tmp/libgui-wb-hdr-metadata.patch" "$OUT/libgui-wb-hdr-metadata.patch" || true
rm -f "$L/tmp/libgui-wb-hdr-metadata.patch" /tmp/inside_libgui.sh
BUILT="$L/work/out/soong/.intermediates/frameworks/native/libs/gui/libgui/android_arm64_armv8-a_shared/libgui.so"
cp "$BUILT" "$OUT/libgui.so"
sha256sum "$OUT/libgui.so"
echo "=== LIBGUI SYMBOL & ALIGN CHECK ==="
TMP=$(mktemp -d /var/tmp/guiel.XXXXXX)
trap 'cd /; umount "$TMP/sys" 2>/dev/null || true; rm -rf "$TMP"' EXIT
mkdir -p "$TMP/sys"
mount -t erofs -o loop,ro,nodev,nosuid,noexec /mnt/e/TB371FC-Recovered-20261217/system_a.img "$TMP/sys"
OLD="$TMP/sys/system/lib64/libgui.so"
NEW="$OUT/libgui.so"
readelf -d "$OLD" | grep NEEDED | awk '{print $5}' | sort > "$TMP/on"
readelf -d "$NEW" | grep NEEDED | awk '{print $5}' | sort > "$TMP/nn"
diff -u "$TMP/on" "$TMP/nn" && echo "LIBGUI_NEEDED_IDENTICAL"
readelf --dyn-syms -W "$OLD" | awk '$7=="UND" && $8!="" {print $8}' | sort -u > "$TMP/ou"
readelf --dyn-syms -W "$NEW" | awk '$7=="UND" && $8!="" {print $8}' | sort -u > "$TMP/nu"
echo "OLD_UND=$(wc -l < "$TMP/ou") NEW_UND=$(wc -l < "$TMP/nu")"
diff -u "$TMP/ou" "$TMP/nu" && echo "LIBGUI_UND_IDENTICAL"
readelf -lW "$NEW" | grep LOAD
echo LIBGUI_BUILT_OK
