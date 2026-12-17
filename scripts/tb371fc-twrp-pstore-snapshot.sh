#!/system/bin/sh
# Run from recovery init after the pstore mount, before USB enumeration.
set -eu
umask 077
capture=/tmp/tb371fc-pstore
mkdir "$capture"
cd "$capture"

cat /proc/sys/kernel/random/boot_id > boot-id.txt
cat /proc/mounts > mounts.txt
if grep -q '^[^ ]* /sys/fs/pstore pstore ' mounts.txt; then
    echo mounted > pstore-status.txt
    for record in /sys/fs/pstore/*; do
        [ -f "$record" ] || continue
        cat "$record" > "pstore-${record##*/}"
    done
else
    echo unavailable > pstore-status.txt
fi

# Seed this boot's console after saving the historical pstore records.
printf '<5>TB371FC-PSTORE-%s\n' "$(cat boot-id.txt)" > /dev/kmsg
dmesg > recovery-dmesg.txt

# Publish only after all reads and the archive write have completed.
tar -cf /tmp/tb371fc-pstore.tar.partial ./*
mv /tmp/tb371fc-pstore.tar.partial /tmp/tb371fc-pstore.tar
