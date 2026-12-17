#!/usr/bin/env bash
# Stock/port comparison of SCM topology and build config; no driver commands.
set -euo pipefail
"${ADB:-adb}" -d shell sh -s <<'DEVICE'
set -eu
[ "$(getprop ro.boot.hardware)" = tb371fc ] || { echo hardware_not_tb371fc; exit 3; }
printf 'kernel=%s\n' "$(uname -r)"
matched=no
for candidate in /sys/bus/platform/drivers/qcom_scm/*/of_node /proc/device-tree/firmware/scm*; do
    [ -r "$candidate/compatible" ] || continue
    compatibles="$(tr '\000' ' ' < "$candidate/compatible")"
    case " $compatibles " in *' qcom,scm '*) ;; *) continue ;; esac
    case "$candidate" in
        /sys/bus/platform/drivers/*)
            if [ -L "${candidate%/of_node}/iommu_group" ]; then
                echo scm_iommu_group=present
            else
                echo scm_iommu_group=not_visible
            fi ;;
        *) echo scm_iommu_group=unknown_platform_link_missing ;;
    esac
    p="$(readlink -f "$candidate")"
    [ -n "$p" ] || continue
    matched=yes
    printf 'compatible=%s\n' "$compatibles"
    flags=none
    ranges=no
    while [ "$p" != / ] && [ "$p" != /sys ] && [ "$p" != /proc ]; do
        if [ "$flags" = none ]; then
            if [ -e "$p/dma-coherent" ]; then flags=explicit_coherent
            elif [ -e "$p/dma-noncoherent" ]; then flags=explicit_noncoherent
            fi
        fi
        if [ -s "$p/dma-ranges" ]; then ranges=yes; fi
        p="$(dirname "$p")"
    done
    printf 'dt_coherency_marker=%s\nnonempty_dma_ranges_in_physical_tree=%s\n' "$flags" "$ranges"
    break
done
[ "$matched" = yes ] || echo scm_node_not_found
if [ -r /proc/config.gz ]; then
    zcat /proc/config.gz | awk '
      /^CONFIG_(ARCH_DMA_DEFAULT_COHERENT|ARCH_HAS_DMA_PREP_COHERENT|DMA_DIRECT_REMAP|QCOM_TZMEM_MODE_SHMBRIDGE)=/ {print; if (/ARCH_DMA_DEFAULT_COHERENT/) d=1}
      END {if (!d) print "ARCH_DMA_DEFAULT_COHERENT=no_entry_in_running_config"}'
else
    echo config=not_exported
fi
DEVICE
