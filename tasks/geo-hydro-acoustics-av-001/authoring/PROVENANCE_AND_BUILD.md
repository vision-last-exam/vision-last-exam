# Provenance and Reproducible Build — `geo-hydro-acoustics-av-001`

## 1. Independent Real-World Ground Truth Provenance

All 8 audio-visual pairs are 100% real-world, synchronously recorded inland hydrological and open-channel fluid-flow videos captured by **8 strictly distinct Wikimedia Commons uploaders** under permissive open licenses (`CC0`, `Public Domain`, `CC BY 3.0`, and `CC BY 4.0`; combined task license `CC-BY-4.0`). No synthetic audio, generative video, voice-over, background music, or human faces appear in any clip (`face_policy = "strict_zero_face"`).

| Video Asset | True Audio Asset | Source Slug | Wikimedia Commons Source File | Creator | License | Window `t0` (s) |
|---|---|---|---|---|---|---:|
| `video_01.mp4` | `audio_02.wav` | `mcconnells_dam` | `File:McConnell's Mill State Park Dam.webm` | Rivadavia.vila | CC0 | 0.8 |
| `video_02.mp4` | `audio_03.wav` | `running_creek` | `File:Running Creek.ogv` | Shiftchange | CC0 | 26.8 |
| `video_03.mp4` | `audio_08.wav` | `franklin_falls` | `File:2022-08-01, Franklin Falls (King County, Washington), video02.webm` | Senapa | CC BY 3.0 | 21.5 |
| `video_04.mp4` | `audio_06.wav` | `schraubenfall` | `File:Schraubenfall Hintertux.webm` | Hungerburg | CC BY 4.0 | 1.0 |
| `video_05.mp4` | `audio_01.wav` | `nijimi_falls` | `File:Nijiminotaki-tochigi-2014-10-26.webm` | Nesnad | CC BY 4.0 | 4.6 |
| `video_06.mp4` | `audio_04.wav` | `merikoski_dam` | `File:Merikoski Dam Oulu 20201031.webm` | Estormiz | CC0 | 8.5 |
| `video_07.mp4` | `audio_05.wav` | `montdore_cascade` | `File:Video de la grande cascade du Mont-Dore.ogv` | Tangopaso | Public domain | 0.3 |
| `video_08.mp4` | `audio_07.wav` | `sahalie_falls` | `File:Sahalie Falls during Winter jm1101.webm` | CubanMojitoCrisis69 | CC0 | 12.5 |

Ground truth (`tests/gt.json`) is the exact synchronous camera-recorded pairing before applying a deterministic fixed-seed derangement (`np.random.default_rng(20260418)`), leaving zero fixed points (`video_0i.mp4 != audio_0i.wav` in source index).

## 2. Deterministic Processing Pipeline

1. **Silent Video Normalization (`video_01.mp4 .. video_08.mp4`)**:
   - Exact `6.20 s` (`186` frames at `30.00 fps`) extracted via FFmpeg `trim=start=<t0>:duration=6.35,setpts=PTS-STARTPTS,fps=30,scale=640:360:force_original_aspect_ratio=increase,crop=640:360,setsar=1,setdar=16/9,format=yuv420p`.
   - Audio, subtitle, data streams, and all container metadata stripped (`-an -sn -dn -map_metadata -1 -metadata:s:v:0 language=und -fflags +bitexact -flags:v +bitexact`).
   - Uniform H.264 High@3.1 constrained-VBR encoding (`-crf 28 -maxrate 420k -bufsize 840k -preset slow`) with forced identical VUI signaling (`-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv`, `-x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709:range=tv:force-cfr=1`), verified character-for-character identical across all 8 files (`Gate 3B`).
2. **Mono Audio Normalization (`audio_01.wav .. audio_08.wav`)**:
   - Exact `6.20 s` (`273,420` samples at `44.1 kHz`, 16-bit signed PCM mono WAV = `546,884` bytes identically across all 8 tracks).
   - DC removal followed by `30 ms` cosine edge tapering **prior** to spectral filtering (eliminating out-of-band window leakage).
   - Zero-phase FFT brickwall bandpass filter (`60 Hz - 9.0 kHz`).
   - RMS normalization to `-22.0 dBFS` (peak safety ceiling `< 0.94`), second passband enforcement, and `1-LSB` triangular-PDF (TPDF) dithering (`seed = 11400 + j`) to flatten out-of-band quantization floors uniformly.
3. **Total Package Size**: `6.667 MiB` uncompressed in Git (well below the `30 MiB` cap; `HF Asset PR: N/A`).

## 3. Offline Audit Reproduction

To reproduce the full ten-gate anti-shortcut audit directly on the committed task assets without network access:

```bash
python3 authoring/build_and_audit.py --audit-only \
  --assets environment/assets \
  --gt tests/gt.json \
  --report authoring/shortcut_gates_report.json
```

All ten hard gates (Gates 1–7, Gate 3B VUI/SAR/frame-dup uniformity, Gate 3C distinct-author microphone-ripple decorrelation, and Gate 3D zero-voice/zero-fade/stationarity verification) are reported in `authoring/shortcut_gates_report.json`.
