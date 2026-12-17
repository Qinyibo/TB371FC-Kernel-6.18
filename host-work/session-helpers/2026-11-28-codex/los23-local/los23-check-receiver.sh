#!/usr/bin/env bash
set -euo pipefail
workspace=${TB371FC_SESSION_ROOT:?set the WSL path to the test workspace}
project=$workspace/work/TB371FC-continue
los=$workspace/work/TB371FC-android-continue
archive=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
for script in "$archive"/*.sh; do bash -n "$script"; done
testdir=$(mktemp -d /var/tmp/tb371fc-cdc-check.XXXXXXXX)
cd "$testdir"
sed 's/\r$//' "$los/scripts/los23/native/start-native.sh" > start-native.sh
sed 's/\r$//' "$los/scripts/los23/native/guard.c" > guard.c
sed 's/\r$//' "$los/scripts/los23/native/test-009.patch" > baseline.patch
patch --fuzz=0 -p1 < baseline.patch
patch --fuzz=0 -p1 < "$archive/los23-cdc-idle.patch"
bash -n start-native.sh
gcc -O2 -Wall -Wextra -Werror -DCDC_IDLE_MS=25 "$archive/tb371fc-cdc-receive.c" -o receive
printf 'abcdefgh' | ./receive 8 > full 2> full.err
cmp full <(printf 'abcdefgh')
grep -Fx 'TB371FC_ANDROID_TRANSFER_FIRST bytes=8' full.err
if printf 'abc' | ./receive 8 > short 2> short.err; then exit 1; fi
grep -Fx 'TB371FC_ANDROID_TRANSFER_CLOSED bytes=3 expected=8 read=0' short.err
if ./receive 8 < <(sleep .2) 2> idle.err; then exit 1; fi
grep -Fx 'TB371FC_ANDROID_TRANSFER_STALLED bytes=0 expected=8 poll=0' idle.err
