#!/bin/bash
set -eu -o pipefail
test "$(id -u)" = 1000
test ! -w /input
cd /input
ASAN=yes KERNEL_SRC=/input/src python3 -B /input/mocks.py
echo GC_ASAN_OK
