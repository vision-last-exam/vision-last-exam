#!/bin/sh
# Run in an empty scratch directory with curl, shasum and FFmpeg.
set -eu
dest=assets
mkdir -p "$dest"
base=https://huggingface.co/datasets/FraunhoferIPK/IndEgo/resolve/c822468b5e0c9c42ebbf2939d3be936c2b203704
curl -fLsS "$base/1_Disassembly/mp4_480/User_17_User_2_412_1510_1_480.mp4" -o d85.mp4
curl -fLsS "$base/1_Disassembly/mp4_480/User_2_User_17_412_1510_1_480.mp4" -o d25.mp4
shasum -a 256 -c <<'SUM'
3fc7555efb80b7c8a3b3a627ff485ce01fb452ee9f2977b5a9385adc59911d92  d85.mp4
627bff75131ec9f182464f33c5221f8baeb6a2555d05175c9adfe1e8517b9434  d25.mp4
SUM
transcode(){
  ffmpeg -v error -y -threads 1 -filter_threads 1 -i "$1.mp4" -an -map_metadata -1 -vf "trim=start_frame=$2:end_frame=$3,setpts=PTS-STARTPTS,crop=$4" -threads 1 -c:v libx264 -preset medium -crf 16 -pix_fmt yuv420p -flags:v +bitexact -fflags +bitexact -movflags +faststart "$dest/$5.mp4"
}
sound(){
  ffmpeg -v error -y -threads 1 -filter_threads 1 -i "$1.mp4" -vn -map_metadata -1 -af "atrim=start=$2:end=$3,asetpts=PTS-STARTPTS" -ar 16000 -ac 1 -c:a pcm_s16le -fflags +bitexact -threads 1 "$dest/$4.wav"
}
transcode d85 962 1707 380:256:50:214 loosen
transcode d25 6747 7125 380:256:50:190 tighten
sound d25 674.7 712.5 tighten
sound d85 96.2 170.7 loosen
