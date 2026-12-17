# Sourced by the Stage-2 CDC server on Tianma display images.
brightness_save=/dev/tb371fc-brightness

display_driver()
{
    local target
    target=$("$bb" readlink "$1/driver") || return 1
    printf '%s\n' "${target##*/}"
}

display_attribute()
{
    [ -r "$1" ] || return 0
    printf '  %s:\n' "${1##*/}"
    "$bb" head -c 4096 "$1"
}

display_report()
{
    local node name driver attr
    for name in ae00000 ae01000 ae94000 ae94400 ae96000 ae96400; do
        for node in /sys/bus/platform/devices/"$name".*; do
            [ -e "$node" ] || continue
            driver=$(display_driver "$node") || driver=unbound
            printf 'Platform %s driver=%s\n' "${node##*/}" "$driver"
        done
    done
    for node in /sys/bus/mipi-dsi/devices/*; do
        [ -e "$node" ] || continue
        driver=$(display_driver "$node") || driver=unbound
        printf 'MIPI DSI %s driver=%s\n' "${node##*/}" "$driver"
    done
    for node in /sys/class/drm/card*-DSI-*; do
        [ -e "$node" ] || continue
        printf 'DRM %s\n' "${node##*/}"
        for attr in status enabled modes; do
            display_attribute "$node/$attr"
        done
    done
    for node in /sys/class/graphics/fb[0-9]*; do
        [ -e "$node" ] || continue
        printf 'Framebuffer %s\n' "${node##*/}"
        for attr in name virtual_size bits_per_pixel stride; do
            display_attribute "$node/$attr"
        done
    done
    for node in /sys/class/backlight/*; do
        [ -e "$node" ] || continue
        driver=$(display_driver "$node/device") || driver=unbound
        printf 'Backlight %s driver=%s\n' "${node##*/}" "$driver"
        for attr in brightness actual_brightness max_brightness bl_power; do
            display_attribute "$node/$attr"
        done
    done
    for node in /sys/kernel/debug/dri/[0-9]*/state; do
        [ -r "$node" ] || continue
        printf 'DRM atomic state %s\n' "$node"
        "$bb" head -c 32768 "$node"
    done
    "$bb" grep -Ei 'DSI|DPU|MDSS' /proc/interrupts || :
}

display_backlight_registers()
{
    local client name bus adapter role registers values enable
    for client in /sys/bus/i2c/devices/*-0011; do
        [ -e "$client" ] || continue
        name=${client##*/}
        if [ "$name" = "$1" ]; then
            role=primary
        else
            bus=${name%%-*}
            adapter=$("$bb" readlink -f "/sys/bus/i2c/devices/i2c-$bus/of_node") || continue
            [ "${adapter##*/}" = i2c@a8c000 ] &&
                [ "$(display_driver "$client")" = dummy ] || continue
            role=secondary
        fi
        registers=/sys/kernel/debug/regmap/$name/registers
        [ -r "$registers" ] || continue
        # 8-bit regmap addresses and values use seven bytes per line ("04: xx\n").
        values=$("$bb" dd if="$registers" bs=7 skip=4 count=2 2>/dev/null) || continue
        enable=$("$bb" dd if="$registers" bs=7 skip=8 count=1 2>/dev/null) || continue
        printf 'KTZ8866 %s %s register readback:\n%s\n%s\n' "$role" "$name" "$values" "$enable"
    done
}

display_brightness()
{
    local node backlight driver before maximum requested actual power saved old
    backlight=
    for node in /sys/class/backlight/*; do
        [ -r "$node/brightness" ] || continue
        driver=$(display_driver "$node/device") || continue
        [ "$driver" = tb371fc-ktz8866 ] || continue
        [ -z "$backlight" ] || return 1
        backlight=$node
    done
    [ -n "$backlight" ] &&
        read -r before < "$backlight/brightness" &&
        read -r maximum < "$backlight/max_brightness" || return 1
    [ "$maximum" = 2047 ] || return 1
    case "$before" in ''|*[!0-9]*) return 1 ;; esac
    if [ -r "$brightness_save" ]; then
        read -r saved old < "$brightness_save" || return 1
        [ "$saved" = "$backlight" ] || return 1
        case "$old" in ''|*[!0-9]*) return 1 ;; esac
    else
        [ "$1" != restore ] || return 1
        old=$before
        printf '%s %s\n' "$backlight" "$old" > "$brightness_save" || return 1
    fi
    case "$1" in
        low) requested=$((maximum / 4)) ;;
        high) requested=$((maximum * 3 / 4)) ;;
        restore) requested=$old ;;
        *) return 1 ;;
    esac
    printf '%s\n' "$requested" > "$backlight/brightness" || return 1
    read -r actual < "$backlight/actual_brightness" &&
        read -r power < "$backlight/bl_power" || return 1
    printf 'KTZ8866 %s before=%s requested=%s actual=%s bl_power=%s\n' \
        "${backlight##*/}" "$before" "$requested" "$actual" "$power"
    display_backlight_registers "${backlight##*/}"
    if [ "$1" = restore ]; then
        "$bb" rm -f "$brightness_save" || return 1
    fi
    [ "$actual" = "$requested" ]
}

display_command()
{
    case "$1" in
        'shell display') display_report ;;
        'display pattern') "$bb" timeout -s KILL 12 "$bb" sh /bin/display-smoke --display-only ;;
        'display brightness low') display_brightness low ;;
        'display brightness high') display_brightness high ;;
        'display brightness restore') display_brightness restore ;;
        *) return 1 ;;
    esac
}
