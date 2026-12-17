#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base=/hy-tmp/tb371fc-migration/runs
inputs=$base/android16-firststage-device01-73193d6
qemu=$PWD/qemu-build/qemu-system-aarch64
system=$PWD/system-composer-019.raw
vendor=$inputs/vendor-b-audit/vendor-b-final-erofs.img
kernel_args='earlycon=qcom_geni,0xa90000 console=ttyMSM0,115200n8 lsm=selinux ip=10.0.2.15::10.0.2.2:255.255.255.0:tb371fc:eth0:off loglevel=8 ignore_loglevel printk.devkmsg=on panic=-1 androidboot.hardware=tb371fc androidboot.verifiedbootstate=orange'
args=(-M tb371fc,spmi-profile=reference,rpmh-profile=reference,prng-virtual=on,kernel-load-base=0xa4000000
      -accel tcg,thread=multi -m 4G -smp 8 -display none -netdev user,id=net0,restrict=on,hostfwd=tcp:127.0.0.1:15566-10.0.2.15:5555 -device virtio-net-device,netdev=net0 -device virtio-gpu-device -monitor none
      -serial unix:serial-022.sock,server=on,wait=off -qmp unix:qmp-022.sock,server=on,wait=off -no-reboot -kernel Image-022
      -initrd initramfs.cpio.gz -append "$kernel_args"
      -drive "if=none,id=system,format=raw,readonly=on,file=$system"
      -device ufs-lu,bus=ufs0,drive=system,lun=0
      -drive "if=none,id=vendor,format=raw,readonly=on,file=$vendor"
      -device ufs-lu,bus=ufs0,drive=vendor,lun=1
      -drive "if=none,id=userdata,format=raw,file=data-022.raw"
      -device ufs-lu,bus=ufs0,drive=userdata,lun=2)
printf '%q ' "$qemu" "${args[@]}" > command-022.sh
printf '\n' >> command-022.sh
exec timeout --kill-after=5 1800 "$qemu" "${args[@]}" < /dev/null
