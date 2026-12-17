#!/usr/bin/env bash
set -u
F=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a/drivers/gpu/drm/msm/dsi/dsi_host.c
awk 'NR>=2150 && NR<=2235 {print NR": "$0}' "$F"
