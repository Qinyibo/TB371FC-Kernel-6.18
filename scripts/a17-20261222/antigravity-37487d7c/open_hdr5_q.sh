#!/bin/sh
set -u
# Tap fullscreen icon in halfscreen player (visible at bottom-right in bili_hdr5.png)
input tap 1791 985
sleep 6
# Controls are now hidden -> tap center to show, tap quality button at bottom-right
input tap 920 1400
sleep 0.3
input tap 1785 2893
sleep 0.5
screencap -p /data/local/tmp/bhdr5q.png
