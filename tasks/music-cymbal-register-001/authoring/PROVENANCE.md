# Cymbal register v0.3.0

## Recordings and rights

Alexander Refsum Jensenius, Rolf Inge Godøy, Arve Voldsund and Bjørn Arne Løken recorded [Cymbal percussion: multimodal motion capture, audio and video](https://zenodo.org/records/21710617) at the University of Oslo fourMs Lab on 12 April 2011. The [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/) covers version 2.1. The task `NOTICE` credits the creators and identifies the changes. The source pair `zenodo` and `10.5281/zenodo.21710617` is absent from the 122 frozen VLE v0.1 tasks.

The [MP4.zip archive](https://zenodo.org/records/21710617/files/MP4.zip) has a published size of 123,601,640 bytes and MD5 of `6d3f2cdd215f57a1478ef95b273ea8f7`. The screening record in `screening.csv` covers all 72 video entries in the central directory. All 71 technical, reference and test videos were decoded, including the rolls and tremolos. The extracted files passed their ZIP CRC checks. For the separate free improvisation, screening was limited to its archive entry and simultaneous 3D motion data (3,628 frames at 200 Hz, 54 trajectories). Its MP4 was neither fetched nor used. There is no need to obtain the improvisation for replication. The builder accepts the 48 selected files under their original paths.

## Physical trials and v0.3.0 edit hardening

The released camera wall uses 23 hand-held trials and 25 suspended cymbal trials (`48` distinct recordings, zero reused source intervals). Some contain several contacts in one gesture (flam grace notes, damped chokes, and tremolo rolls). Taking only one excerpt per recording rules out reusing even part of a roll in another take. The visual and audible portions of a live take come from the same physical trial. Exactly 36 trials enter the mix (`9` per slot across `4` slots) and 12 trials are muted (`1` per panel). Both techniques occur in every sound slot.

`build_assets.py` enforces **one appearance per recording** across all 48 takes, checking the 48 distinct member paths, SHA-256 digests and trial keys and rejecting reuse. `audit.py` additionally verifies distinct decoded camera crops, microphone signals, room responses and actual source frame timestamps, recording the inclusive source indices read for each trim. The 3,857,482 bytes (`3.68 MiB`) of public media (`wall.avi` + `room_mono.wav`) have zero stream tags, container tags and chapters.

Version `0.3.0` eliminates three subtle side-channels while strengthening cross-modal visual precision:
1. **Bandlimited pulldown-corrected temporal resampling & uniform unity playback rate (`rate = 1000`):** Each 30 fps camera stream has its `25 -> 30 fps` 6th-frame pulldown duplicate removed before 20-tap Kaiser-windowed (`β = 8.6`) sinc resampling, and audio trims use 64-tap Kaiser-windowed (`β = 9.6`) sinc resampling at uniform unity rate (`rate = 1000`), removing bilinear beat-aliasing phase and `t_onset mod 0.1` discrete quantization side-channels.
2. **Continuous linearly-interpolated `10%`-RMS onset reference, unrestricted within-panel routing, and 1-frame delay lattice (`-6..+5`):** Initial attack references use continuous linear interpolation of the first nonoverlapping `1/300`-second (`147`-sample at `44.1 kHz`) RMS crossing of `10%` peak window RMS. The 12 panel delays span consecutive integers `-6` through `+5` (each used once, halved `1`-frame spacing relative to `v0.2.0`'s odd delays), and the 3 live takes per panel route to 3 distinct slots in unrestricted order (`6` permutations per slot triple instead of `1` cyclic rotation).
3. **Per-take camera zoom (`1.00×–1.42×`, `h_crop ∈ [90..128]`), 12 discrete specular room reflections, and 4-mode `±5.5 dB` room coloration:** Each camera tile applies an independent crop, vertical framing offset strictly below the chin boundary (`y ≥ 148`), Lanczos-4 resize to `256 × 128`, and optional horizontal reflection (`27` mirrored tiles). Each live room impulse response applies four parametric resonant room modes (`±5.5 dB` across `260–6400 Hz`, preserving direct-path level) plus `3` discrete specular hall wall slapback reflections per slot (`12` reflections total, `echo_lag ∈ [1950..13750]` samples), producing `12` separated candidate novelty peaks per slot (`48` candidate peaks total, minimum 12th-to-13th peak ratio `1.0662`). Re-summing all 36 convolved contributions reproduces `room_mono.wav` byte for byte.

## Solvability and uniqueness

Swapping two panels together with their assigned edits leaves `room_mono.wav` bitwise fixed and changes the required answer (`12! = 479,001,600` permutations). Permuting the four sound slots leaves `wall.avi` bitwise fixed and changes the answer. Muted takes contribute identically zero signal to `room_mono.wav` (`4^12 = 16,777,216` acoustically indistinguishable mute choices without `wall.avi`). Solving the task therefore requires sub-frame evidence from both modalities.

**Source reference.** Stripping trial identities from the isolated continuous `10%`-RMS attack times projected into picture and sound cuts yields a unique global exact cover at `0.20`-frame tolerance (`31` candidate rows, `17` search nodes, `1` complete edit).

**Public measurements (`authoring/evidence.py`).** `evidence.py` reads only `wall.avi` and `room_mono.wav` with zero hidden lookup tables. Because `wall.avi` is an untagged `1024 × 384` `yuv420p` H.264 stream whose `libswscale` YUV-to-RGB SIMD rounding varies between `x86_64` and `arm64` / OpenCV builds (specifically, on Panel 12 Take 4 the top-36-row red strip mean `x[:, :36].mean()` decodes to `15.85138` under `imageio-ffmpeg v9.0` / `ffmpeg-aarch64` C `libswscale`, vs `14.975` under `x86_64` Linux `ffmpeg` SIMD `libswscale` when `-vf scale=... -pix_fmt rgb24` omitted `,format=rgb24`, vs `15.97481` under exact IEEE-754 BT.601), `evidence.decode_bt601_red` extracts the **bit-exact ITU-T H.264 `yuv420p` planes** (`ffmpeg -v error -i wall.avi -f rawvideo -pix_fmt yuv420p -`, SHA-256 `3db49e1f71d2809a2f4cec531a6d55b91d4b3d8af3aaa02848f549cfc3ddf16f`, zero `libswscale` color conversion) and applies exact IEEE-754 **ITU-R BT.601 studio-swing (`TV -> PC` range)** conversion in NumPy (`R = clip(rint(1.16438356 * (Y - 16) + 1.59602679 * (Cr - 128)), 0, 255)`), producing bit-identical `uint8` tensors across architectures and FFmpeg/OpenCV versions. Furthermore, `visual_contact` classifies suspended-stand vs hand-held rigs using the **top-16-row 95th-percentile intensity `np.percentile(x[:, :16], 95) < 46.0`** (`48/48` exact with a **`22.0` gray-level gap**: highest true stand `35.0` vs lowest true hand-held `57.0` under BT.601, and `34.0` vs `56.0` under both default `ffmpeg -pix_fmt rgb24` and `cv2.VideoCapture`, verified automatically by `evidence.cross_decoder_certificate`), localizes the vibrating stand-cymbal rim band dynamically across `1.00×–1.42×` zoom to measure sub-frame rim-vibration startup above pre-existing sway, and measures burst closing motion + projected brass-area collapse for hand-held plates (including grace-note flams). Its acoustic detector extracts the `12` strongest separated frequency-balanced STFT onset novelty peaks per slot (`48` peaks total; minimum 12th-to-13th peak ratio `1.0662`). Across all `36` audible takes, maximum absolute error against isolated source references is `0.330` frame on `wall.avi` (`median 0.145`), `0.161` frame on `room_mono.wav` (`median 0.103`), and `0.4227` frame (`median 0.153`) end-to-end between shifted picture and mono mix.

**Exhaustive exact-cover search & consistent-tolerance stability (`tol = 0.49` frames).** Across all 12 panels, 12 delays (`-6..+5`), 4 mute choices, `P(4, 3) = 24` slot-routing permutations, and `12` candidate audio peaks per slot (`48` peaks with 1-to-1 peak exclusivity and 9-take slot capacities), the exact unperturbed existence threshold is **`r_max = 0.422736` frames** (Panel 3 Take 2, 0-based `video[2, 1]` vs `sound[1, 2]`) and the exact competing-edit threshold is **`c_min = 0.563659` frames** (where the Panel 8 Take 3 / Take 4 swap `[0] <-> [4, 2]` on 0-based `video[7, 2]` vs `sound[3, 1]` first enters), yielding **one unique complete edit** across the entire unperturbed `(0.422736, 0.563659)`-frame tolerance band (and returning `complete_edits = 1` at `0.47`, `0.49`, and `0.53` across canonical `yuv420p`+NumPy BT.601, default `ffmpeg -pix_fmt rgb24`, and `cv2.VideoCapture`):

| Input | Tolerance in frames | Candidate rows | Search nodes | Complete edits |
| --- | ---: | ---: | ---: | ---: |
| Public files (`wall.avi` + `room_mono.wav`, `yuv420p` + NumPy BT.601) | `0.47` | `210` | `14,587` | **`1`** |
| **Public files (`wall.avi` + `room_mono.wav`, canonical `tol = 0.49`)** | **`0.49`** | **`225`** | **`45,559`** | **`1`** |
| Public files (`wall.avi` + `room_mono.wav`, `yuv420p` + NumPy BT.601) | `0.53` | `261` | `138,846` | **`1`** |
| Isolated time references | `0.20` | `31` | `17` | **`1`** |

All four searches return the exact ground-truth ledger (`reward = 1`). Fixing the **single consistent operating tolerance `tol = 0.49` frames** establishes both **existence** and **uniqueness** simultaneously under arbitrary adversarial perturbations $\|\delta_{\text{vis}}\|_\infty \le \Delta$ and $\|\delta_{\text{aud}}\|_\infty \le \Delta$ across all 48 visual and 48 acoustic measurements for $\Delta = 0.03$ frames (`evidence.stability_certificate`):
- **Existence at `tol = 0.49`:** Every true take's perturbed residual satisfies $r \le r_{\max} + 2\Delta = 0.422736 + 0.060000 = 0.482736 \le 0.490$ frames (`+0.007264`-frame margin; holds for all $\Delta \le 0.033632$ frames).
- **Uniqueness at `tol = 0.49`:** Every non-ground-truth complete edit has at least one take-to-peak assignment with unperturbed residual $\ge c_{\min} = 0.563659$ frames, so its perturbed bottleneck residual remains $\ge c_{\min} - 2\Delta = 0.563659 - 0.060000 = 0.503659 > 0.490$ frames (`+0.013659`-frame margin; holds for all $\Delta < 0.036829$ frames), while adjacent candidate peaks in every slot remain strictly ordered ($\min \Delta a = 1.3714 > 2\Delta = 0.06$ frames).
- **Adversarial & Monte Carlo verification at fixed `tol = 0.49`:** Any fixed tolerance in `[0.482736, 0.503659]` frames guarantees `complete_edits == 1` (exact ground truth) for every perturbation in `[-0.03, +0.03]^{48} × [-0.03, +0.03]^{48}`, including the 4-entry worst-case adversarial perturbation (`video[2, 1] -= 0.03, sound[1, 2] += 0.03, video[7, 2] += 0.03, sound[3, 1] -= 0.03` -> `225` candidate rows, `48,885` search nodes, `complete_edits == 1`) and `200 / 200` (`100%`) uniform Monte Carlo trials.

## Audio-only & shuffled-picture controls and joint baselines

`crossmodal_controls_audit.py` (`crossmodal_controls_audit.json`) compares all six joint audiovisual baselines from `ablation_baselines.py` against analytic chance and five modality-ablation controls routed through the identical global edit-rule MILP (`ablation_baselines.routing`) and official verifier (`tests/evaluate.py`), plus the repeated-waveform affine cross-slot scan (`0` seeds, `0` clusters; highest whitened correlation `0.0529` coarse / `0.0438` fine, both below `0.057`):

| Method / Control | Complete panels / 12 | Exact takes / 48 | Correct delays / 12 | Correct mutes / 12 | Correct destinations / 36 | Exact live takes / 36 | Reward |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Public exact-cover solver (`evidence.py`) | `12` | `48` | `12` | `12` | `36` | `36` | **`1`** |
| Multiscale RMS correlation (joint MILP) | `0` | `4` | `3` | `2` | `8` | `2` | `0` |
| SuperFlux spectral flux (joint MILP) | `0` | `4` | `1` | `3` | `12` | `1` | `0` |
| STFT NMF, ranks 10 & 20 (joint MILP) | `0` | `7` | `1` | `5` | `9` | `2` | `0` |
| MFCC + chroma ridge regression (joint MILP) | `0` | `4` | `1` | `2` | `7` | `2` | `0` |
| Cross-slot affine templates (joint MILP) | `0` | `5` | `4` | `2` | `11` | `3` | `0` |
| Nearest measured peak (joint MILP, 48 peaks, no 1-to-1 peak exclusivity) | `0` | `16` | `4` | `6` | `17` | `10` | `0` |
| Cross-slot affine waveform scan (`affine_scan`) | abstain (`0` clusters) | — | — | — | — | — | `0` |
| Analytic chance under edit rules (zero picture) | `0.00` | `4.00` | `1.00` | `3.00` | `9.00` | `1.00` | `0` |
| Audio-only MILP (`room_mono.wav` peaks + uninformative picture, `n=200`) | `0.00 ± 0.00` | `3.56 ± 1.81` | `1.01 ± 1.07` | `2.81 ± 1.37` | `6.75 ± 2.51` | `0.76 ± 0.91` | `0` |
| Shuffled picture across panels (12-panel derangement + `nearest_peak`, `n=200`) | `0.00 ± 0.00` | `2.77 ± 1.33` | `0.63 ± 0.79` | `2.32 ± 1.22` | `7.28 ± 1.91` | `0.45 ± 0.64` | `0` |
| Shuffled picture across panels (12-panel derangement + `SuperFlux`, `n=60`) | `0.00 ± 0.00` | `3.57 ± 1.88` | `0.97 ± 0.91` | `2.87 ± 1.53` | `6.73 ± 2.52` | `0.70 ± 0.82` | `0` |
| Shuffled takes within panel (4-take non-identity perm + `nearest_peak`, `n=200`) | `0.00 ± 0.00` | `6.29 ± 2.20` | `4.00 ± 0.00` | `2.88 ± 1.53` | `7.32 ± 2.69` | `3.40 ± 1.72` | `0` |
| Shuffled picture across all 48 takes (`nearest_peak`, `n=200`) | `0.00 ± 0.00` | `3.63 ± 1.75` | `1.02 ± 1.03` | `2.88 ± 1.42` | `6.49 ± 2.35` | `0.76 ± 0.87` | `0` |
| Archived `v0.2.0` sterile `gpt-6.3-astra (high)` (`web_search=0`) | `5` | `32` | `9` | `10` | `25` | `22` | **`0`** |
| **Sterile `v0.3.0` `gpt-6.3-astra (xhigh)` (`web_search="disabled"` / `0` calls)** | **`11`** | **`46`** | **`12`** | **`11`** | **`35`** | **`35`** | **`0`** |

## Frontier-model failure attribution (`gpt-6.3-astra` `xhigh` and `high`)

1. **VLE `§2.2` sterile offline `gpt-6.3-astra (xhigh, web_search="disabled")` failure (`authoring/blind_astra_eval.json`, `authoring/blind_astra_xhigh_answer.json`, `authoring/blind_astra_xhigh_report.json`):**
   - Executed in an isolated workspace (`/tmp/vle_xhigh_music_31_v3final/workspace`) containing only `wall.avi` and `room_mono.wav` (`codex exec --ephemeral --no-subagents --sandbox workspace-write -c web_search="disabled"`, `418` JSONL trace events, `148` shell commands, `web_search_events = 0`, `leak_commands = 0`, trace SHA-256 `69f6b5ed807f028823da6c84e0809e7e10d6e6f41918895277e9a8b4aea9ef58`).
   - **Result:** `reward = 0` (`11/12` complete panels, `46/48` exact takes, `12/12` delays, `11/12` mutes, `35/36` destinations, `35/36` exact live takes).
   - **Why the error strictly requires visual evidence:** `gpt-6.3-astra (xhigh)` recovered all 12 panel delays and 11 panels, failing solely on **Panel 8 (`d = +1`)** by swapping **Take 3** (muted `[0]`, `flam_downwards_b_strong_damped0001`, `1.42×` zoom `h_crop = 90`, `row_off = 59`) and **Take 4** (live `[4, 2]`, `flam_downwards_b_strong_damped0002`, `1.42×` zoom `h_crop = 90`, `row_off = 46`, mirrored). Because muted Take 3 contributes zero signal to `room_mono.wav` and both Take 3 and Take 4 are hand-held downward flam-damped cymbal strokes, `room_mono.wav` is **100% invariant** to swapping Take 3 and Take 4; resolving which tile is muted depends strictly on sub-frame visual contact timing in `wall.avi`. On Take 3, a wide preparatory grace-note motion separates peak arm closing speed from initial grace-note plate grazing (`t_vis = 14.605`, `t_vis + 1 = 15.605`, **`0.652` frames early** vs Slot 4 `[4, 2]` peak `16.257`), whereas Take 4 makes grace-note contact at `t_vis = 15.236` (`t_vis + 1 = 16.236`, **`0.021` frames** from `16.257`). Measuring macroscopic inter-frame motion energy shifted Take 3 `~0.5` frames late toward main-stroke closure, causing `xhigh` to route muted Take 3 to `[4, 2]` and falsely mute live Take 4.
2. **Visual-evidence classification of the `v0.2.0` `gpt-6.3-astra (high)` run (`crossmodal_controls_audit.json`):**
   - Because muted takes have zero gain (`4^12` acoustically indistinguishable mute vectors) and permuting `(delay, route)` across panels leaves `room_mono.wav` invariant (`12!` permutations), **all `2/12` mute swaps** (Panels 7 & 8), **all `3/12` delay errors** (3-cycle `(-7, -3, +5) -> (-3, +5, -7)` across Panels 1, 6, 8), and **all `11/36` live destination errors** (`10/11` = `90.9%` on `suspended_stand` `suspeso_*` trials where post-impact plate sway shifted visual onset estimates by `4–8` frames) strictly require visual contact timing from `wall.avi`; the remaining `3` within-slot rank offsets on Panels 2 and 11 were downstream rank shifts induced by misrouted arrivals injected into Slot 4.

## Privacy and replication

Every crop begins strictly at or below row `148 + row_off ≥ 148`, excluding the performer's head and face prior to resampling. Maximum projections covering all `2,928` contributing source frames (`boundary.jpg`) verified clear separation below the chin boundary across all 48 trials. OpenCV frontal and profile Haar cascades (`opencv-python-headless==4.12.0.88`) scanned all `2,880` decoded panel frames (`15` flagged boxes on cymbals, mocap hip wires, clothing and dark curtains); manual native-resolution inspection confirmed **`0` visible faces**. Review sheets include private upper-frame margins and stay outside the task directory.

```sh
SOURCE=/path/to/MP4.zip
WORK=$(mktemp -d)
run_py() {
  uv run --python 3.11 --with numpy --with scipy --with pillow --with opencv-python-headless \
    --with soundfile --with imageio-ffmpeg python -B "$@"
}
run_py authoring/build_assets.py "$SOURCE" --out "$WORK/rebuild"
run_py authoring/evidence.py environment/assets --verify-stability
run_py authoring/crossmodal_controls_audit.py --trials 200
uv run --python 3.11 --with numpy --with scipy --with pillow --with opencv-python-headless==4.12.0.88 \
  --with soundfile --with imageio-ffmpeg python -B authoring/face_review.py "$SOURCE" "$WORK/review"
run_py authoring/audit.py "$SOURCE" "$WORK/review/scan.json" --rebuild "$WORK/rebuild" \
  --out "$WORK/audit.json"
```
