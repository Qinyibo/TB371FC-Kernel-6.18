#!/usr/bin/env bash
set -u
ACK=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "--- dispcc-sm8250 rcg2 ops ---"
grep -o 'clk_rcg2_[a-z_]*ops' "$ACK/drivers/clk/qcom/dispcc-sm8250.c" | sort | uniq -c
echo "--- gcc-sm8250 rcg2 ops ---"
grep -o 'clk_rcg2_[a-z_]*ops' "$ACK/drivers/clk/qcom/gcc-sm8250.c" | sort | uniq -c
echo
echo "--- ACK floor ops ---"
grep -n -A14 'const struct clk_ops clk_rcg2_shared_floor_ops' "$ACK/drivers/clk/qcom/clk-rcg2.c"
echo
echo "--- ACK shared ops (for comparison) ---"
grep -n -A14 'const struct clk_ops clk_rcg2_shared_ops' "$ACK/drivers/clk/qcom/clk-rcg2.c"
echo
echo "--- ACK clk_rcg2_shared_no_init_park ---"
grep -n -A12 'static int clk_rcg2_shared_no_init_park' "$ACK/drivers/clk/qcom/clk-rcg2.c"
