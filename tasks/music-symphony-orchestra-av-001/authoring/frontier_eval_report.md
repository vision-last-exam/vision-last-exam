# Frontier Model Blind Self-Evaluation Report: `music-symphony-orchestra-av-001`

## Evaluation Protocol
- **Isolation**: Airgapped offline directory containing only `instruction.md`, `video_01.mp4 .. video_08.mp4`, and `audio_01.wav .. audio_08.wav` (identical SHA-256 to `environment/assets/`).
- **Web Search**: Strictly disabled (`web_search = 0`).
- **Tools**: Full local code execution (Python 3.11, `opencv-python`, `numpy`, `scipy`, `PIL`, `ffmpeg`), shell, and direct image inspection via file-read tools.
- **Time Pressure**: None (unhurried execution with full reasoning budget).

## Results Summary

| Model / Baseline | Harness / Code Exec | Airgapped (`web_search=0`) | Correct Pairs | Pair Accuracy | Binary Reward | Notes |
|---|---|---|---:|---:|---:|---|
| Random Bijection | Analytical | Yes | `1.0 / 8` (exp.) | `12.50%` | `0.000025` | `8! = 40,320` permutations |
| Text-Only / Audio-Only / Visual-Only | Analytical | Yes | `1.0 / 8` (exp.) | `12.50%` | `0.000025` | Zero mutual information (`I = 0`) |
| Classical A/V Cross-Correlation + Hungarian (`Gate 4`) | Python/OpenCV/SciPy | Yes | `0–1 / 8` | `0.0% – 12.5%` | `0` | All 12 (`0-lag` and `±3-lag`) matrices `<= 1/8` |
| **`Claude Opus 5.6 (xhigh)`** | Autonomous Agent + Python/CV/DSP | Yes (`web_search=0`) | **`0 / 8`** | **`0.00%`** | **`0`** | ~15 min, 170 analysis artifacts |
| **`GPT-6.3 Astra (xhigh)`** | Autonomous Agent + Python/CV/DSP | Yes (`web_search=0`) | **`3 / 8`** | **`37.50%`** | **`0`** | ~3h 20m, 190 analysis artifacts |

## Per-Item Breakdown

| Video | Ground Truth | `Claude Opus 5.6 (xhigh)` | `GPT-6.3 Astra (xhigh)` |
|---|---|---|---|
| `video_01.mp4` | `audio_05.wav` | `audio_06.wav` (wrong) | `audio_05.wav` (**correct**) |
| `video_02.mp4` | `audio_07.wav` | `audio_03.wav` (wrong) | `audio_02.wav` (wrong) |
| `video_03.mp4` | `audio_02.wav` | `audio_08.wav` (wrong) | `audio_03.wav` (wrong) |
| `video_04.mp4` | `audio_08.wav` | `audio_05.wav` (wrong) | `audio_08.wav` (**correct**) |
| `video_05.mp4` | `audio_01.wav` | `audio_04.wav` (wrong) | `audio_04.wav` (wrong) |
| `video_06.mp4` | `audio_04.wav` | `audio_01.wav` (wrong) | `audio_01.wav` (wrong) |
| `video_07.mp4` | `audio_06.wav` | `audio_02.wav` (wrong) | `audio_06.wav` (**correct**) |
| `video_08.mp4` | `audio_03.wav` | `audio_07.wav` (wrong) | `audio_07.wav` (wrong) |

## Failure Analysis & Anti-Shortcut Confirmation
1. **`Claude Opus 5.6 (xhigh)` (`0/8`, `reward = 0`)**:
   - Explicitly tested global bow-reversal vs. audio-onset alignment and verified statistical non-significance against the random null (`p = 0.41` with per-pair lag; `p = 0.77 - 0.99` with uniform lag).
   - Previously discovered noise-floor loudness inversion (`< 60 Hz` / `> 12 kHz`) was completely neutralized by tight raw loudness matching (`4.69 dB` span) and zero-phase `60 Hz - 12 kHz` bandpass filtering.
   - Attempted visual trumpet-participation 3/5 grouping (`{v01, v02, v08}` vs. `{a03, a06, a07}`), misassigning `v01` vs. `v07` and failing all within-group continuous legato alignments.
2. **`GPT-6.3 Astra (xhigh)` (`3/8`, `reward = 0`)**:
   - Built a 4-pixel grid pyramidal Lucas-Kanade optical-flow pipeline projected onto section bowing directions, zoomed section crops (principal cello, first violins, double basses, conductor baton), and 16,384-point Hann STFT spectral flux and harmonic pitch trackers.
   - Found **zero** container, codec, noise-floor, or metadata side channels.
   - Correctly recovered `video_01 -> audio_05`, `video_04 -> audio_08`, and `video_07 -> audio_06` via real physical bow-reversal/release kinematics, but swapped `video_05 <-> video_06` and mis-cycled `video_02 / video_03 / video_08`.
