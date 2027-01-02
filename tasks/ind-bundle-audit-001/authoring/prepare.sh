#!/bin/sh
set -eu
mkdir -p "$1"
view() {
    ffmpeg -v error -threads 1 -filter_threads 1 -i "$2" -an -map_metadata -1 -vf "trim=start_frame=$3:end_frame=$(( $3 + ${6:-900} )),setpts=PTS-STARTPTS,crop=$4" -c:v libx264 -preset medium -crf 15 -pix_fmt yuv420p -flags:v +bitexact -fflags +bitexact -movflags +faststart -threads 1 "$1/$5.mp4"
}
view "$1" 12.mp4 5980 336:160:104:300 black
ffmpeg -v error -threads 1 -filter_threads 1 -i 12.mp4 -vn -map_metadata -1 -af 'atrim=start=598:end=688,asetpts=PTS-STARTPTS' -ac 1 -ar 16000 -c:a pcm_s16le -fflags +bitexact -threads 1 "$1/black.wav"
view "$1" 49.mp4 5996 288:160:168:172 gray 720
