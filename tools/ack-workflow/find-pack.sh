#!/bin/bash
echo "=== grep sd-samples in /var/tmp (scripts only) ==="
grep -rl 'sd-samples' /var/tmp --include='*.sh' --include='*.py' --include='*.ps1' 2>/dev/null | head -20
echo
echo "=== grep payload pack in /var/tmp scripts ==="
grep -rl 'payload/board.dtb\|payload/Image\|BOARD_DTB' /var/tmp --include='*.sh' --include='*.py' 2>/dev/null | head -20
echo
echo "=== /var/tmp/verify-094 contents ==="
ls -la /var/tmp/verify-094/ 2>/dev/null
ls -la /var/tmp/verify-094/rd/ 2>/dev/null | head
echo
echo "=== tb371fc-los23-local dirs matching test-094/093 ==="
ls -dl /var/tmp/tb371fc-los23-local-20261128/*094* /var/tmp/tb371fc-los23-local-20261128/*093* 2>/dev/null
