# Authoring & Provenance Notes (`music-drum-tab-001`)

## 1. Task Positioning & Originality
- **Domain:** `D09 Music & Acoustics`
- **Capability:** `III. Super-Decoding`
- **Modality:** `silent_video` (`audio_removed = true`, `1920x768 @ 60 fps`, `21.22 s`, `strict_zero_face`)
- **Source & License:** De-identified academic research excerpt from YouTube video `ytKTf--YVYg` (`YouTube-Standard-Academic-Research`).
- **De-identification & Media Hygiene:** Extracted a continuous `21.22 s` multi-regime excerpt (`74.52s–95.72s` of source), cropped vertically to `1920x768` (`y = 36..804`) to remove both the lower synchronized sheet-music overlay (`y = 804..1080`) and the narrow upper chin/neck edge (`y = 0..36`, enforcing `strict_zero_face`), removed the top-left channel watermark via localized delogo (`x=90, y=18, w=240, h=58`), stripped all audio streams (`-an`), and re-encoded cleanly (`H.264 yuv420p`, `CRF 19`, `-map_metadata -1 -map_chapters -1 -movflags +faststart`) as neutral `/workspace/input.mp4` (`10.56 MiB <= 30 MiB`).
- **Novelty vs. Existing `D09` Tasks:** Existing silent music transcription tasks in VLE focus on single-instrument melodic pitch decoding (`music-guitar-tab-001/002`, `music-piano-silent-001/002/003`, `music-erhu-silent-001`), single-surface desktop percussion (`music-penbeat-silent-001`), or audio-visual cymbal/rhythm matching. `music-drum-tab-001` introduces the first silent **full-kit four-limb drum tablature** task in compound **`12/8` meter**: a solver must simultaneously decode two hands and two feet across seven distinct kit voices (`C`, `HH` closed `x` vs. open `o`, `T1`, `T2`, `S`, `FT`, `BD`) synchronized across three camera angles, while tracking four structurally distinct rhythmic regimes inside one continuous performance (closed-hi-hat 16th groove, syncopated snare/tom turnaround breaks with flams, heavy open-hi-hat chorus grooves with subtle cross-bar limb substitutions, and a continuous 24-strike 16th-note floor-tom/rack-tom/snare roll bar).

## 2. Solvability Reason
1. **Decisive Multi-View Visual Cues:** Every required strike and articulation state is directly observable across the three synchronized views of `/workspace/input.mp4` at `60 fps`:
   - *Left panel (overhead view):* unobstructed geometry of all seven drum/cymbal zones (`C` left/right crashes, `HH`, `T1`, `T2`, `S`, `FT`) to disambiguate adjacent pads (e.g., `T1` vs. `T2` vs. `S` vs. `FT`) and stick trajectory endpoints.
   - *Top-right panel (angled 3/4 view):* vertical stick elevation, contact rebound, and hi-hat cymbal separation/oscillation to separate real strikes from preparatory stick hovers or cross-pad transits.
   - *Bottom-right panel (foot cam):* direct close-up of the left foot on the hi-hat pedal (pressed down for closed `"x"` vs. lifted/relaxed for open `"o"`) and right foot on the bass-drum pedal driving the kick beater (`"BD"`).
2. **Visual Extraction & Rhythmic Quantization Chain:** From the `60 fps` stream (`1,273` frames, `~3.00 s` per `12/8` bar, `~7.5` frames per 16th-note slot), a solver locks onto the steady compound `12/8` pulse grid anchored by Beat 1 of Bar 1 through the closing Crash+Kick downbeat on Beat 1 of Bar 8, fuses overhead contact geometry with 3/4 stick elevation to isolate true drum/cymbal impacts on each voice, reads left-foot pedal state to classify hi-hat strikes as closed `"x"` vs. open `"o"`, tracks right-foot beater impacts for `"BD"`, and quantizes all four limbs onto the 24-slot grid per bar.
3. **Physical Determinism & Uniqueness:** Every note in the target 8-bar score (`158` strikes across `7` full `12/8` bars + `Bar 8` Beat 1 closing downbeat) is performed cleanly without obscured camera cuts or post-truncation uncertainty. At `~125 ms` per 16th-note slot (`7.5` frames at `60 fps`), adjacent subdivisions remain cleanly resolvable in `60 fps` video, and the bar-by-bar 24-slot representation maps deterministically to the synchronized notation.

## 3. Ground Truth Provenance
Ground truth (`tests/gt.json`, `158` total strikes) is derived directly from the synchronized drum sheet music engraved in the original source recording (`ytKTf--YVYg`, documented in `authoring/gt_verification_sheet.jpg`, zero human faces) and independently verified frame-by-frame against physical stick, cymbal, and pedal impacts across all three camera views:
- All four source notation pages covering Bars 1–8 (`gt_verification_sheet.jpg`) specify exact staff positions (`C` ledger line above staff, `HH` top space with closed `x` vs. open `o` articulation, `T1` space 4, `T2` line 4, `S` space 3, `FT` space 2, `BD` space 1).
- Frame-level physical cross-checking confirmed exact correspondence between engraved notation and physical execution on all 158 strikes, including subtle cross-bar variations (e.g., `Bar 3` Beat 1 slot 3 is `BD` while `Bar 7` Beat 1 slot 3 is `S`; `Bar 2` & `Bar 4` slots 22–23 strike `T2` on the top-right rack tom pad; `Bar 6` executes a continuous 24-hit 16th-note `FT`/`T1`/`S` roll framed by `C+BD` downbeats on slots 0 and 12).

| Bar | Regime Description | Total Strikes | `C` | `HH` | `T1` | `T2` | `S` | `FT` | `BD` |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Closed-HH 16th groove opening into two open-HH accents | 22 | 0 | 11 | 0 | 0 | 5 | 0 | 6 |
| 2 | Syncopated snare/flam + kick break into `T1`/`S`/`T2` fill | 18 | 1 | 0 | 4 | 2 | 7 | 0 | 4 |
| 3 | Heavy open-HH chorus groove (`BD` on slot 3) | 24 | 2 | 10 | 0 | 0 | 5 | 0 | 7 |
| 4 | Syncopated snare/flam + kick break into `T1`/`S`/`T2` fill | 18 | 1 | 0 | 4 | 2 | 7 | 0 | 4 |
| 5 | Heavy open-HH chorus groove (`BD` on slot 3) | 24 | 2 | 10 | 0 | 0 | 5 | 0 | 7 |
| 6 | Continuous 16th-note `FT`/`T1`/`S` roll bar with `C+BD` accents | 26 | 2 | 0 | 4 | 0 | 2 | 16 | 2 |
| 7 | Heavy open-HH chorus groove (`S` substitution on slot 3) | 24 | 2 | 10 | 0 | 0 | 6 | 0 | 6 |
| 8 | Closing Beat-1 downbeat (`C+BD` on slot 0) | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| **Total** | **Continuous 7-bar + downbeat excerpt (`21.22 s`)** | **158** | **11** | **41** | **12** | **4** | **37** | **16** | **37** |

## 4. Shortcut & Non-Visual Baseline Audit
- **Blind Text-Only / Metadata-Only Baseline (`reward = 0`):** Each bar encodes `7 x 24 = 168` categorical grid slots across `8` coupled bars (`2^1176` lower-bound output space, uniform random chance `<< 0.001%`). Prompt examples contain placeholders only, the input path is neutral (`/workspace/input.mp4`), and container tags/chapters/metadata are stripped.
- **Audio-Only Shortcut (`N/A` / `reward = 0`):** `modality = "silent_video"` with `audio_removed = true`; `ffprobe` confirms `0` audio streams.
- **Single-Frame / Template-Repetition Shortcut (`reward = 0`):** A single frame cannot reveal temporal strike order, 16th-note phase alignment, or foot-pedal dynamics. Furthermore, naive bar-copying fails because the excerpt switches across four distinct rhythmic regimes and embeds subtle single-slot limb variations across otherwise similar chorus bars (`Bar 3`/`Bar 5` `BD` on slot 3 vs. `Bar 7` `S` on slot 3).

## 5. Frontier Model Self-Evaluation
- **Model & Harness:** `openai/gpt-6.3-astra` (`reasoning_effort = high`, `web_search = disabled`) in a Harbor `0.31.0` Codex Docker sandbox (`2` vCPU, `4 GB` RAM) with Python, OpenCV, SciPy, Pillow, and FFmpeg code execution enabled.
- **Evaluated Clip:** Evaluated on the same `74.52s–95.72s` silent delogoed `60 fps` clip (`1920x804`) prior to trimming the empty top `36 px` edge for the final `1920x768` zero-face export (all drum pads, cymbals, sticks, and pedals across all three views are pixel-identical).
- **Result:** **`reward = 0.0`** (`Exceptions = 0`, `13m 33s` total wall time / `10m 28s` net agent execution, `51` shell commands, `4.86M` input tokens).
  - *Granular breakdown:* **`5/8` exact bars** (`Bars 1, 5, 6, 7, 8` exact; `Bars 2, 3, 4` incorrect) and **`5/7` exact kit voices** (`C`, `HH`, `T1`, `T2`, `FT` exact; `S` and `BD` incorrect).
  - *Failure analysis:* Even with programmatic optical-flow/frame-differencing scripts and iterative visual inspection of zoomed contact strips, the frontier model failed on two fine-grained spatio-temporal percussion challenges:
    1. **False-positive snare contacts during rapid tom-to-snare transit (`Bars 2 & 4`, slot 17):** During the rapid 16th-note transition from `T1` (slot 15) to double snare hits (slots 18–19), the model misclassified hovering stick transit motion above the snare pad as a real strike on slot 17 in both Bars 2 and 4.
    2. **Cross-limb substitution confusion across similar chorus bars (`Bar 3`, slot 3):** Between the repeating heavy open-HH chorus bars, `Bar 3` and `Bar 5` execute a fast right-foot `BD` kick on slot 3 while `Bar 7` substitutes a left-hand `S` hit on slot 3. On `Bar 3`, the model missed the subtle kick beater impact (`BD`) and falsely transcribed a snare strike (`S`), illustrating the high visual-motor precision required to jointly track fast hand-vs-foot substitutions at `60 fps`.
