# Provenance and Reproducible Build Notes: `music-symphony-orchestra-av-001`

## 1. Source Media Provenance
- **Source Platform**: Wikimedia Commons
- **Source File**: `File:MYA_Symphony_Orchestra-_Symphonie_Fantastique_II_Un_Ball.webm`
- **Canonical URL**: <https://commons.wikimedia.org/wiki/File:MYA_Symphony_Orchestra-_Symphonie_Fantastique_II_Un_Ball.webm>
- **Performers / Creator**: Midwest Young Artists Symphony Orchestra (Berlioz, *Symphonie Fantastique*, Movement II: *Un Bal*)
- **License**: Creative Commons Attribution 3.0 Unported (`CC BY 3.0`, <https://creativecommons.org/licenses/by/3.0/>)
- **Native Stream Properties**: `1280x720`, `29.97003 fps` (`30000/1001`), duration `460.3 s`, live stereo hall recording (`48 kHz` Vorbis).
- **Face / Privacy Policy**: `public_video_exception` — single locked wide-stage concert hall performance shot (conductor seen from behind; distant orchestra members on stage; zero close-up portraits).

## 2. Deterministic Asset Construction
All 8 clips are extracted from disjoint, non-repeating continuous-arco legato orchestral passages inside verified static tripod wide-stage spans (top-wall luminance drift `wall_mad <= 1.69` pixels across every clip, zero camera cuts/pans/zooms, zero pizzicato plucks, zero staccato silence gaps, spacing `>= 9 s` between start timestamps):

| Video Clip | Source Start (`s`) | Native Frames (`29.97 fps`) | Exact Duration (`s`) | Raw Pre-Norm RMS (`dBFS`) | Assigned Shuffled Audio |
|---|---:|---:|---:|---:|---|
| `video_01.mp4` | `109.0` | `56` | `1.8685` | `-34.35` | `audio_05.wav` |
| `video_02.mp4` | `154.0` | `56` | `1.8685` | `-32.51` | `audio_07.wav` |
| `video_03.mp4` | `160.0` | `56` | `1.8685` | `-33.76` | `audio_02.wav` |
| `video_04.mp4` | `169.0` | `56` | `1.8685` | `-31.38` | `audio_08.wav` |
| `video_05.mp4` | `247.0` | `56` | `1.8685` | `-30.42` | `audio_01.wav` |
| `video_06.mp4` | `268.0` | `56` | `1.8685` | `-32.78` | `audio_04.wav` |
| `video_07.mp4` | `319.0` | `56` | `1.8685` | `-29.66` | `audio_06.wav` |
| `video_08.mp4` | `352.0` | `56` | `1.8685` | `-33.68` | `audio_03.wav` |

### Video Processing
- Native frame-rate passthrough (`-fps_mode passthrough -frames:v 56`) preserving exact `29.97003 fps` with zero resampling jitter.
- Scaled cleanly to `960x540`, encoded with `libx264` (`-crf 22 -preset slow -pix_fmt yuv420p -movflags +faststart`), audio stripped (`-an`), container metadata stripped (`-map_metadata -1 -fflags +bitexact`).

### Audio Processing
- Extracted from the exact frame-locked source window (`89,690` samples at `48,000 Hz`, mono, matching `56 / (30000/1001) = 1.86853 s`).
- Filtered with a transparent zero-phase 6th-order Butterworth bandpass filter (`60 Hz - 12,000 Hz`, `scipy.signal.sosfiltfilt`) to retain 100% of audible orchestral fundamentals and harmonics while removing infrasonic (`< 60 Hz`) HVAC/hall rumble and ultrasonic (`> 12 kHz`) noise-floor gain-inversion side channels.
- RMS-normalized to `-20 dBFS` (`0.10` linear RMS) and saved as uncompressed `48 kHz` 16-bit mono PCM WAV (every file is byte-for-byte identical at `179,424` bytes, zero metadata).
- Shuffled using a fixed derangement (`0` fixed points). Total packaged media payload across all 16 files is `5.34 MiB` (`5,603,031` bytes).

## 3. Reproducing Build and Seven-Gate Audit
Run `authoring/build_and_audit.py`:
- Audit existing assets directly against all 7 anti-shortcut gates:
  ```bash
  python3 authoring/build_and_audit.py --audit-only --assets-dir environment/assets --gt tests/gt.json
  ```
- Rebuild assets from a local copy of the Wikimedia Commons source video and run the 7-gate audit:
  ```bash
  python3 authoring/build_and_audit.py --source /path/to/MYA_Symphony_Orchestra-_Symphonie_Fantastique_II_Un_Ball.webm --assets-dir environment/assets --gt tests/gt.json
  ```
