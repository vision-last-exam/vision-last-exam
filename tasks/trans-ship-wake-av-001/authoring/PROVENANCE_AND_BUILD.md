# Provenance & Build Manifest (`trans-ship-wake-av-001`)

All 8 clips are real exterior maritime recordings from Wikimedia Commons by **8 strictly independent original authors** (`CC0` / `CC BY 3.0`, compatible under task-level `CC-BY-3.0`, zero NC/ND/SA, `strict_zero_face`, zero watermarks/speech/horns/music).

| Video | GT Audio | Original Author | License | `t0` | Wikimedia Commons Source Title |
|---|---|---|---|---|---|
| `video_01.mp4` | `audio_05.wav` | `Спасимир` | `CC BY 3.0` | `110.0s` | `File:Towboat IRIS-2 Danube-Black sea Canal ,2011.08.17..mts.webm` |
| `video_02.mp4` | `audio_06.wav` | `Jan Ainali` | `CC BY 3.0` | `4.0s` | `File:Gotlandsfärjan 2.webm` |
| `video_03.mp4` | `audio_07.wav` | `火車柏` | `CC BY 3.0` | `50.0s` | `File:110-01-21重載運輸船 BigLift Shipping HAPPY ROVER 首航高雄 (S1進港有鳴笛→1035碼頭) 船籍荷蘭 NLD 兩隻吊桿各別荷重400噸.webm` |
| `video_04.mp4` | `audio_01.wav` | `FkMohr` | `CC BY 3.0 de` | `0.5s` | `File:FähreKreuzlingen.webm` |
| `video_05.mp4` | `audio_04.wav` | `Hương Lúa . MT` | `CC BY 3.0` | `188.0s` | `File:High-speed trains in crisis, Speedboats, Speedboats run with real fast, 60fps.webm` |
| `video_06.mp4` | `audio_08.wav` | `Kauko Helavuo` | `CC BY 3.0` | `65.0s` | `File:Goodbye Helsinki! (2010) - Cruise Ship NORWEGIAN SUN.webm` |
| `video_07.mp4` | `audio_02.wav` | `Benoît Prieur` | `CC0` | `15.3s` | `File:Bateau à Flic-en-Flac (2018).webm` |
| `video_08.mp4` | `audio_03.wav` | `Leonhard Weese` | `CC BY 3.0` | `10.5s` | `File:Foilcat passing slower ferry in Hong Kong.webm` |

## Build Parameters (Exact Container Uniformity)
- **Video**: `5.60 s` (`140` frames, `25.0 fps`, `1280x720`, H.264 High@L4.0, `yuv420p`, `bt709 tv`, `setsar=1, setdar=16/9`, `start=0.000000`, `language=und`, `-map_metadata -1`, `+bitexact`). `video_06.mp4` (`c4`) cropped top `92%` height to remove bottom credit text.
- **Audio**: `5.60 s` (`246,960` samples, `44,100 Hz` mono `PCM16`, exact `493,964 B`/WAV), zero-phase Butterworth `60-9,200 Hz` bandpass, `-20.00 dBFS` RMS, 20 ms cosine fades, `clip = 0.00%`.
- **Zero-Fixed-Point Derangement**: Lossless audio rename ensures `video_i != audio_i` for all 8 pairs (0 fixed points, 0 periodic blocks). Total media: **`7.380 MiB`** (`WAV=3.769 MiB`, `MP4=3.611 MiB`).
