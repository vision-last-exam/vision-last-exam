#!/bin/sh
set -eu
video=$1
out=$2
ffmpeg -nostdin -loglevel error -threads 1 -i "$video" -filter_threads 1 -map 0:v:0 -vf 'trim=start_frame=8400:end_frame=11300,setpts=PTS-STARTPTS,crop=800:368:0:74' -an -map_metadata -1 -map_chapters -1 -c:v libx264 -preset fast -pix_fmt yuv420p -crf 19 -x264-params chroma-qp-offset=-6 -threads 1 -movflags +faststart -y "$out/pass.mp4"
ffmpeg -nostdin -loglevel error -threads 1 -i "$video" -filter_threads 1 -map 0:a:0 -af 'atrim=start_sample=8064000:end_sample=10848000,asetpts=PTS-STARTPTS' -map_metadata -1 -map_chapters -1 -ar 24000 -c:a pcm_s16le -threads 1 -fflags +bitexact -y "$out/platform.wav"
