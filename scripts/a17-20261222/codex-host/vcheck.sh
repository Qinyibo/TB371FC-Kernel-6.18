#!/bin/sh
set -eu
umask 077
modprobe erofs
dir=$(mktemp -d /var/tmp/r7-ero.XXXXXX)
cd "$dir"
exec unshare -m --net --propagation private python3 -B -u <HOST_HOME>/Documents/Codex/2026-12-21/tb371fc-android-17-qpr2-ack-6-2/work/deploy_vendor_check.py
