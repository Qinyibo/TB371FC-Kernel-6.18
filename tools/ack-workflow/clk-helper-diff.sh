#!/usr/bin/env bash
set -u
OUR=/var/tmp/tb371fc-los23-local-20261128/kernel-memfd-ashmem-r1/source
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
for f in drivers/clk/qcom/clk-rcg2.c drivers/clk/qcom/clk-alpha-pll.c drivers/clk/qcom/clk-rpmh.c; do
    echo "######## $f ########"
    diff -u "$ACK/$f" "$OUR/$f" | sed -n '3,130p'
    echo
done
