#!/bin/bash
# Run on the Linux build host, outside the checkout.
set -euo pipefail
: "${ANDROID_BUILD_TOP:?set to AOSP17 root}"
: "${TB371FC_HOST:?set to TB371FC scripts/los23/host}"
here=$(dirname "$(realpath "$0")")
export JAVA_HOME="$ANDROID_BUILD_TOP/prebuilts/jdk/jdk21/linux-x86"
export PATH="$JAVA_HOME/bin:$ANDROID_BUILD_TOP/out/host/linux-x86/bin:$PATH"
api="$ANDROID_BUILD_TOP/prebuilts/sdk/36/public/android.jar"
mkdir classes
javac --release 11 -classpath "$api" -d classes "$TB371FC_HOST/VenusMediaCodecProbe.java" "$here/VenusSeek.java"
d8 --lib "$api" --min-api 34 --output venus.jar classes/*.class
mkdir clips
cd clips
for size in 1920x1080 3840x2160; do
 for codec in h264 hevc; do
  for g in 36 1; do
   f=$size-$codec-$g
   opt=(-c:v libx264 -x264-params scenecut=0)
   if [ "$codec" = hevc ]; then opt=(-c:v libx265 -x265-params pools=4:frame-threads=2:bframes=0:scenecut=0:log-level=error); fi
   ffmpeg -nostdin -v error -f lavfi -i "testsrc2=size=$size:rate=30" -frames:v 36 "${opt[@]}" -threads 4 -g "$g" -bf 0 -pix_fmt yuv420p -preset ultrafast -crf 26 "$f.mp4"
   python3 "$TB371FC_HOST/make-venus-fixture.py" "$f.mp4" "$f.$codec"
   ffmpeg -nostdin -v error -threads 4 -i "$f.mp4" -pix_fmt yuv420p -f framehash -hash sha256 "$f.hash"
  done
 done
done
cd ..
ffmpeg -nostdin -v error -f lavfi -i testsrc2=size=3840x2160:rate=30 -frames:v 240 -c:v libx265 -x265-params pools=4:frame-threads=2:bframes=0:keyint=30:min-keyint=30:open-gop=0:scenecut=0:log-level=error -threads 4 -pix_fmt yuv420p -preset ultrafast -crf 28 -tag:v hvc1 clips/seek.mp4
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames -skip_frame nokey -show_entries frame=pts_time -of csv clips/seek.mp4
