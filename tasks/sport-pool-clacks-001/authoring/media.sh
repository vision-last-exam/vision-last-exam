#!/bin/sh
set -eu
assets="$(dirname "$0")/../environment/assets"
ffmpeg -nostdin -loglevel warning -threads 1 -i "$1" -filter_threads 1 \
  -map 0:v:0 -map_metadata -1 -an -vf 'crop=1920:576:0:192,setpts=N*1001/60000/TB' \
  -frames:v 360 -r 60000/1001 -fps_mode cfr -c:v libx264 -threads 1 -crf 12 -preset fast \
  -pix_fmt yuv420p -movflags +faststart "$assets/table.mp4"
ffmpeg -nostdin -loglevel warning -threads 1 -i "$1" -filter_threads 1 \
  -map 0:a:0 -map_metadata -1 -vn -af 'aformat=sample_fmts=s16,atrim=end_sample=288288' \
  -c:a pcm_s16le -threads 1 -fflags +bitexact "$assets/room.wav"
