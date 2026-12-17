#!/usr/bin/env bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-Kernel-Evolution
scratch=/var/tmp/tb371fc-tianma-20261128-codex/cdc-fixture
mkdir -p "$scratch/dev" "$scratch/sys/class/backlight/0-0011/device" "$scratch/proc"
for script in "$repo/scripts/"{build-tb371fc-linux618-diagnostic,build-tb371fc-linux618-display-payload,build-tb371fc-linux618-source,build-tb371fc-r108-recovery-load-check,pack-tb371fc-source-recovery,tb371fc-linux618-autoreturn,tb371fc-linux618-display-cdc,tb371fc-linux618-display-smoke}.sh; do
    bash -n "$script"
done
sed -e "s@/sys/@$scratch/sys/@g" -e "s@/dev/@$scratch/dev/@g" \
    -e "s@/proc/@$scratch/proc/@g" "$repo/scripts/tb371fc-linux618-display-cdc.sh" > "$scratch/display-cdc.sh"
cat > "$scratch/busybox" <<'EOF'
#!/bin/sh
exec "$@"
EOF
chmod +x "$scratch/busybox"
bb=$scratch/busybox
node=$scratch/sys/class/backlight/0-0011
ln -sfn ../../tb371fc-ktz8866 "$node/device/driver"
printf '128\n' > "$node/brightness"
printf '2047\n' > "$node/max_brightness"
printf '0\n' > "$node/bl_power"
ln -sfn brightness "$node/actual_brightness"
printf '176: 123 0 0 mipi-dsi\n' > "$scratch/proc/interrupts"
mkdir -p "$scratch/sys/bus/i2c/devices/"{0-0011,1-0011,i2c-1,i2c@a8c000}
ln -sfn ../i2c@a8c000 "$scratch/sys/bus/i2c/devices/i2c-1/of_node"
ln -sfn ../dummy "$scratch/sys/bus/i2c/devices/1-0011/driver"
for regmap in "$scratch/sys/kernel/debug/regmap/"{0-0011,1-0011}; do
    mkdir -p "$regmap"
    for reg in 0 1 2 3 4 5 6 7 8; do
        printf '%02x: %02x\n' "$reg" "$((reg + 10))"
    done > "$regmap/registers"
done
. "$scratch/display-cdc.sh"
display_command 'shell display' | grep -F 'Backlight 0-0011 driver=tb371fc-ktz8866'
display_command 'display brightness low' | grep -F 'before=128 requested=511 actual=511 bl_power=0'
display_command 'display brightness high' | grep -F 'before=511 requested=1535 actual=1535 bl_power=0'
display_command 'display brightness restore' | grep -F 'before=1535 requested=128 actual=128 bl_power=0'
display_backlight_registers 0-0011
test ! -e "$brightness_save"
if display_command 'display brightness 470'; then exit 1; fi
if display_command 'display brightness restore'; then exit 1; fi
python3 "$repo/scripts/write-tb371fc-colorbars.py" > "$scratch/pattern"
test "$(stat -c '%s' "$scratch/pattern")" -eq $((2944 * 1840 * 4))
python3 "$repo/scripts/test-tb371fc-linux618-diagnostic-init.py" \
    "$repo/scripts/tb371fc-linux618-diagnostic-init.sh"
