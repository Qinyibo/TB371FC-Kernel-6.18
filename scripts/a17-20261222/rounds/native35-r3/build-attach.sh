#!/bin/sh
set -eu
export PATH=/bin:/usr/bin:/sbin:/usr/sbin LC_ALL=C
R=/mnt/e/TB371FC-Repair-1219
P=$R/build-01a291a2-r2
Q=$R/native35-01a291a2-r3
N=/root/ack-net.A9YKhA
B=/root/ack-10a.KE7rGK
U=$R/TB371FC-Kernel-Evolution/aosp17/kernel/unified
cd "$N/build"
set -o pipefail
umask 077
for i in /proc/[0-9]*/comm; do
 if read -r a < "$i" 2>/dev/null; then case "$a" in apk|make|clang*|ninja|soong_build) echo BUSY;exit 15;; esac;fi
done
exec 9>.compile-lock
flock -n 9
tag=attach-$(date -u +%H%M%S)
echo "BEGIN $tag"
C="$Q/attach"
test "$(readlink -f src)" = "$N/build/src"
files="dwc3/core.c dwc3/core.h dwc3/drd.c dwc3/gadget.c typec/tcpm/tcpm.c typec/tcpm/qcom/qcom_pmic_typec.c typec/tcpm/qcom/qcom_pmic_typec.h typec/tcpm/qcom/qcom_pmic_typec_port.c"
if [ ! -d pre-attach ]; then
 echo '95b02c89b4be8203612558360a8340f8c3a82cf8ddf01a50e27dc5570528547e  out/Module.symvers' | sha256sum -c -
 echo '0140888a4739ea32ee41bdcd3330f7f1c3dcbeb4f6ae380d424189fb0d0ba51a  src/drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.c' | sha256sum -c -
 test ! -e src/drivers/usb/typec/tcpm/bc12.h
 for f in $files; do
  case "$f" in *qcom_pmic_typec_port.c) src="$B/build/change-r1/qcom_pmic_typec_port.c";; *) src="src/drivers/usb/$f";; esac
  cmp "$src" "$C/old/drivers/usb/$f"
 done
 mkdir -p pre-attach
 for f in $files; do cp -p "src/drivers/usb/$f" "pre-attach/${f##*/}"; done
 cp out/Module.symvers pre-attach/net35.symvers
 cp out/arch/arm64/boot/Image.gz pre-attach/net35.gz
 cp out/drivers/usb/typec/tcpm/tcpm.ko pre-attach/tcpm.ko
else
 sha256sum -c pre-attach/current.sha256
fi
t=$(mktemp -d "$N/build/apply.XXXXXX")
cp -r "$C/old/drivers" "$t/"
(cd "$t"; patch --no-backup-if-mismatch -p1 -F0 < "$C/bc12-attach.patch")
for f in $files typec/tcpm/bc12.h; do
 q=drivers/usb/$f
 cmp "$C/new/$q" "$t/$q"
 if ! cmp -s "src/$q" "$t/$q"; then cp "$t/$q" "$t/next"; mv "$t/next" "src/$q";fi
done
for f in $files typec/tcpm/bc12.h; do sha256sum "src/drivers/usb/$f"; done > pre-attach/current.sha256
sha256sum "$C/bc12-attach.patch"
sed '/^cmp live.config/,$d' network.sh > attach.sh
cat >> attach.sh <<'END'
echo '9b1d2bcd46ddba3faf56282838d068d6f78be115c7b30374ed54051fec92a1c3  out/.config' | sha256sum -c -
build drivers/usb/dwc3/core.o drivers/usb/dwc3/drd.o drivers/usb/dwc3/gadget.o drivers/usb/typec/tcpm/tcpm.o drivers/usb/typec/tcpm/qcom/qcom_pmic_typec_port.o drivers/usb/typec/tcpm/qcom/qcom_pmic_typec.o
build Image.gz modules
cd out
for f in drivers/usb/typec/tcpm/tcpm.ko drivers/usb/typec/tcpm/qcom/qcom_pmic_tcpm.ko; do llvm-strip --strip-debug -o "$f.staged" "$f"; sha256sum "$f.staged"; done
sha256sum arch/arm64/boot/Image Module.symvers .config
END
mount -t proc -o nosuid,nodev,noexec proc "$N/proc"
cleanup(){
 rc=$?
 trap - EXIT
 umount "$N/proc" || rc=99
 echo "EXIT=$rc" | tee "$Q/$tag.exit"
 tail -12 "$Q/$tag.log"
 exit "$rc"
}
trap cleanup EXIT
env -i HOME=/root PATH=/bin:/usr/bin:/sbin:/usr/sbin chroot "$N" /bin/sh /build/attach.sh > "$Q/$tag.log" 2>&1
