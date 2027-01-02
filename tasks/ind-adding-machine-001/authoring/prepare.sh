#!/bin/sh
# Run with a scratch directory as the current directory.
set -eu
name=Keystrokes_in_a_vintage_mechanical_calculator.webm
src="https://upload.wikimedia.org/wikipedia/commons/c/c7/$name"
test -f Keystrokes.webm || curl -fLsS "$src" -o Keystrokes.webm
echo 'f501bfd99170b6a1a56fe7b0ed6948dea83510eca985ac1a036b88570b6250a4  Keystrokes.webm' | shasum -a 256 -c -
mkdir -p assets
# Original frames [326,716). Start audio on the same native frame boundary.
# The original picture and microphone share the timeline. Keep source lag.
ffmpeg -nostdin -v error -threads 1 -filter_threads 1 -i Keystrokes.webm \
  -map 0:v:0 -an -vf 'trim=start_frame=326:end_frame=716,setpts=PTS-STARTPTS' \
  -threads 1 -c:v libx264 -preset medium -crf 12 -pix_fmt yuv420p -r 30000/1001 \
  -map_metadata -1 -movflags +faststart assets/bench.mp4
ffmpeg -nostdin -v error -threads 1 -filter_threads 1 -i Keystrokes.webm \
  -map 0:a:0 -vn -af 'atrim=start_pts=479699:end_pts=1053573,asetpts=PTS-STARTPTS' \
  -threads 1 -c:a pcm_s16le -map_metadata -1 assets/bench.wav
