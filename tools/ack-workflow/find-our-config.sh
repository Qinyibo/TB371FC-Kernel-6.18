#!/bin/bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1
ACK=/var/tmp/ack-61865-build
echo "=== our tree: build dirs / configs ==="
ls -d "$OUR"/* 2>/dev/null
echo
echo "-- any .config under our tree --"
find "$OUR" -maxdepth 3 -name '.config' -printf '%p  %s\n' 2>/dev/null
echo
echo "=== ACK config ==="
ls -l "$ACK/out/.config" "$ACK/out/modules.builtin" 2>/dev/null
echo
echo "=== our modules dir? ==="
find "$OUR" -maxdepth 3 -name 'modules.builtin' -printf '%p\n' 2>/dev/null
echo
echo "=== which kernel dir does the 094 payload come from? ==="
ls -l "$OUR/out/arch/arm64/boot/Image" 2>/dev/null
cat "$ACK/../kernel.sha256" 2>/dev/null | head -3
