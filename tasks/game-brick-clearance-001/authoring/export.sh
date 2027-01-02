#!/bin/sh
# Provide the original Group 03 video as argument 1 and an empty directory as argument 2.
set -eu
mkdir -p "$2"
ffmpeg -nostdin -loglevel error -threads 1 -ss 38 -i "$1" -t 124 -an -sn -dn \
    -filter_threads 1 -vf 'crop=232:210:744:650,fps=30' -c:v libx264 -threads 1 \
    -preset medium -crf 14 -map_metadata -1 -map_chapters -1 -fflags +bitexact \
    -flags:v +bitexact "$2/build.mp4"
ffmpeg -nostdin -loglevel error -threads 1 -ss 38 -i "$1" -t 124 -vn -sn -dn \
    -filter_threads 1 -ac 1 -ar 48000 -c:a pcm_s16le -threads 1 -map_metadata -1 \
    -map_chapters -1 -fflags +bitexact "$2/table.wav"
