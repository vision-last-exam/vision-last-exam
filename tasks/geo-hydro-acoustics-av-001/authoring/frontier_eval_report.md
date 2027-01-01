# Frontier Model Self-Evaluation — `geo-hydro-acoustics-av-001`

## 1. Evaluation Protocol

Both mainstream frontier models were evaluated strictly offline (`web_search = 0`, zero network access) inside isolated airgapped agent workspaces containing **only** the public task media (`8` silent MP4s + `8` normalized WAVs + neutral task instructions), with full Python code-execution enabled (`numpy`, `scipy`, `cv2`, `matplotlib`, `PIL`, `ffmpeg`), generous unhurried compute budgets, and zero access to ground truth or authoring files.

## 2. Final Blind-Test Results (Delivered Asset Set)

| Frontier Model | Agent Harness & Code Execution | Airgapped (`web_search=0`) | Valid Bijection | Exact Match (Reward) | Pair Accuracy (`X/8`) | Matched Pair | Highest-Confidence Pick |
|---|---|---:|---:|---:|---:|---|---|
| **Claude Opus 5.6 (`xhigh`)** | Cursor Cloud Agent + Python DSP/CV | Yes | Yes | **`0`** | **`1/8 (12.50%)`** | `video_04 -> audio_06` (`55%`) | `video_02 -> audio_02` (`65%`, **wrong**) |
| **GPT-6.3 Astra (`xhigh`)** | Cursor Cloud Agent + Python DSP/CV | Yes | Yes | **`0`** | **`1/8 (12.50%)`** | `video_08 -> audio_07` (`35%`) | `video_05 -> audio_06` (`70%`, **wrong**) |
| *Random Uniform Permutation (`8! = 40,320`)* | — | — | — | *`0.0025%`* | *`12.50%`* | — | — |

## 3. Per-Item Breakdown

| Video | True Audio | Scene | Claude Opus 5.6 (`xhigh`) | GPT-6.3 Astra (`xhigh`) |
|---|---|---|---|---|
| `video_01.mp4` | `audio_02.wav` | `mcconnells_dam` | `audio_01.wav` (wrong) | `audio_04.wav` (wrong) |
| `video_02.mp4` | `audio_03.wav` | `running_creek` | `audio_02.wav` (wrong) | `audio_08.wav` (wrong) |
| `video_03.mp4` | `audio_08.wav` | `franklin_falls` | `audio_04.wav` (wrong) | `audio_05.wav` (wrong) |
| `video_04.mp4` | `audio_06.wav` | `schraubenfall` | `audio_06.wav` (**correct**) | `audio_03.wav` (wrong) |
| `video_05.mp4` | `audio_01.wav` | `nijimi_falls` | `audio_05.wav` (wrong) | `audio_06.wav` (wrong) |
| `video_06.mp4` | `audio_04.wav` | `merikoski_dam` | `audio_07.wav` (wrong) | `audio_01.wav` (wrong) |
| `video_07.mp4` | `audio_05.wav` | `montdore_cascade` | `audio_03.wav` (wrong) | `audio_02.wav` (wrong) |
| `video_08.mp4` | `audio_07.wav` | `sahalie_falls` | `audio_08.wav` (wrong) | `audio_07.wav` (**correct**) |

## 4. Red-Team Strategy & Shortcut Audit

- **Zero cross-model agreement (`0/8`)**: Opus and Astra agreed on zero pairs, and their single correct guesses did not overlap (`video_04` vs `video_08`), confirming no hidden shortcut or exploitable bias.
- **Exhaustive DSP/CV attack resistance**:
  - **Opus 5.6** extracted full contact sheets, spectrograms, Welch PSDs, whitening/detrending plots, optical flow, frame-level AV sync tests, and camera-pan vs spectral-drift tests; it reported zero reliable sync pairs and subjective confidence of `35%-65%`.
  - **GPT-6.3 Astra** spent 22 minutes executing RANSAC video stabilization, ballistic free-fall gravity arrival-time projection of waterfall packets to impact points, 44-band STFT PCA common-mode trajectory analysis, masked background camera-shake acceleration vs 10-band audio cross-correlation, and multi-lag (`k = 1..16`) RGB foam covariance — yet still achieved only `1/8 (12.50%)`, with its top three high-confidence picks (`70%`, `60%`, `60%`) all incorrect.
  - Both models independently confirmed **zero container, metadata, duration, file-size, loudness, or device-clustering shortcuts**.

## 5. Iterative Red-Team Hardening Summary (4 Rounds)

1. **Round 1 (`N = 6`)**: Opus scored `3/6 (50.0%, EM = 0)` — exposed geyser eruption surge kymograph and river camera panning.
2. **Round 2 (`N = 8`)**: Opus scored `8/8 (100.0%, EM = 1)` — forensic audit uncovered two previously unguarded side channels: uneven MP4 VUI `bt709` color signaling (`Gate 3B`) and same-uploader/codec `2.5-9.5 kHz` microphone-ripple clustering (`r = +0.82`, `Gate 3C`).
3. **Round 3 (`N = 8`, 9 gates)**: Opus dropped to `4/8 (50.0%, EM = 0)` (`0/4` on stationary inland turbulent quartet) — audit isolated two final micro-anchors (coastal wave surge and faint distant tourist voice harmonics).
4. **Round 4 (final delivered `N = 8`, 10 gates)**: All 8 clips strictly distinct-author, stationary inland flows (`std05 <= 0.37 dB`, zero voice harmonics, uniform VUI/SAR, `max|r500| = 0.326 < 0.35`). Both **Opus 5.6 (`xhigh`)** and **GPT-6.3 Astra (`xhigh`)** collapsed to **`1/8 (12.50%)`, `EM = 0`**.
