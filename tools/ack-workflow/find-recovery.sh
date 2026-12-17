#!/bin/bash
echo "=== recovery img candidates (today) ==="
find /var/tmp -maxdepth 5 -name 'recovery*.img' -newermt '2026-12-01 00:00' -printf '%T@ %p  %s\n' 2>/dev/null | sort -n | tail -12
echo
echo "=== recent test dirs ==="
ls -dl /var/tmp/tb371fc-los23-local-20261128/*/ 2>/dev/null | tail -8
echo
echo "=== pack scripts in los23 tree ==="
find /var/tmp/tb371fc-los23-local-20261128 -maxdepth 2 -name '*.sh' -newermt '2026-11-30' -printf '%T@ %p\n' 2>/dev/null | sort -n | tail -15 | awk '{print $2}'
