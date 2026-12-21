#!/bin/sh
set -u
# Tap fullscreen icon [ ] visible at bottom-right of video in bili_hdr5q.png (1785, 1040)
input tap 1785 1040
sleep 1.2
# Show controls & tap quality button (4K/1080P)
input tap 920 1400
sleep 0.3
input tap 1785 2893
sleep 0.5
screencap -p /data/local/tmp/bhdr5menu.png
