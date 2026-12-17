set -eu
base=/var/tmp/tb371fc-tianma-20261128-codex
old=/var/tmp/tb371fc-overnight-20261128/m2-unified/out
printf 'Previous build objects: '; find "$old" -type f -name '*.o' -printf . | wc -c
printf 'Current build objects: '; find "$base/m2-tianma-r2/out" -type f -name '*.o' -printf . | wc -c
printf 'Current latest tasks:\n'; tail -7 "$base/build-r2.log"