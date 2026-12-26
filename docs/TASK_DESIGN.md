> **Language / 语言:** **English** | [中文](TASK_DESIGN_zh.md)

# VLE Task Design & Acceptance Criteria

This document specifies the content and quality standards for new tasks (`[Task]`) and benchmark audits in **Vision's Last Exam (VLE)**. Once automated CI checks pass, reviewers evaluate submissions against these **4 criteria**. For repository layout, submission commands, and attribution rules, see [CONTRIBUTING.md](../CONTRIBUTING.md).

---

## 1. Task Positioning & Originality

### 1.1 Domain Classification

- **Principle:** Classify by the core scientific or application discipline of the target phenomenon, not by the recording device or generic tool (e.g., phone video of tapping watermelons for ripeness belongs in `bio-*`, not `art-*`; matching indoor multi-view photos to a floor plan belongs in `geo-*`).
- **New domains:** Tasks fitting one of the existing 12 domains must use the corresponding prefix. To introduce a domain outside the existing 12 (e.g., astronomy, materials chemistry, robotic manipulation, ocean/meteorology), open an `[Idea]` Issue to confirm a new prefix before building the PR.

### 1.2 Capability Classification

Classify by the **primary bottleneck that defeats human observers**:

- **I. Micro-Perception:** An individual signal lies beyond human sensory thresholds (sub-threshold scale, low contrast, brief transient, microscopic/clinical lesion, or millisecond-scale audiovisual offset).
  - **Examples:** `comm-paper-impressions-001` (inkless paper impressions), `med-ultrasound-lesion-001` (lesion tracking in ultrasound sweeps), `art-av-tapdance-sync-001` / `bio-av-horse-gait-sync-001` / `ind-av-lathe-sync-001` (pure audiovisual rhythm alignment).
  - **Common misclassifications:** Engine-fault diagnosis (`ind-machine-fault-av-001`), welding voltage inference (`ind-mig-welding-001`), rolling-shutter guitar pitch decoding (`music-guitar-rollingshutter-001`), and geolocation (`geo-geolocation-001`) invert hidden physical states or locations and belong in **III. Super-Decoding**.
- **II. Hyper-Capacity:** Each individual step or element is tractable for a human, but target count, sequence length, multi-layer spatial folding, or dense occlusion exceeds human working memory capacity.
  - **Examples:** `game-jigsaw-reconstruct-001`, `art-origami-crease-001`, `art-papercut-*`, `game-mahjong-shuffle-001` (136-tile shuffle tracking).
  - **Common misclassifications:** Speed, heading, and ball-trajectory dynamics (`trans-f1/rally/rail-speed`, `sport-cueball/snooker/tennis`) are physical inversions rather than high-capacity state tracking and belong in **III. Super-Decoding**.
- **III. Super-Decoding:** Inverting hidden physical quantities, internal states, occluded actions, semantic content, or geographic location from visible or audiovisual surface observations.
  - **Examples:** Hidden-object counting or liquid fill-fraction inversion (`phys-balloon-count-*`, `phys-hidden-prop-av-001`), shake-table resonance (`geo-shaketable-drift-001`), rotary pulley phase (`ind-pulley-phase-001`), odometry/speed, lip reading, silent instrument transcription, and geolocation.

### 1.3 Originality & Duplication Policy

- **Core criterion:** Whether the underlying visual bottleneck or physical inference mechanism undergoes a qualitative change.
- **Not accepted (near-duplicate variants):** Changing only the video source, scene, subject, language, or item count while retaining the same underlying solving mechanism (`v0.1` multi-variant series are retained as frozen baseline items; community PRs do not accept near-duplicate variants).
- **Strict review (adjacent tasks):** Same domain with a distinct physical/visual mechanism (e.g., silent piano key geometry vs. fretless erhu bowing vs. rolling-shutter string standing waves), or a qualitative leap in information deprivation and complexity (e.g., 52-card shuffle to 136-tile identical-back mahjong shuffle). Crowded categories (especially Capability III) are held to a stricter bar.
- **Prioritized:** New domains outside the current 12, or wholly original paradigms within existing domains—particularly strengthening **II. Hyper-Capacity** and **I. Micro-Perception**.

---

## 2. Difficulty Threshold: Beyond Human Limits & Frontier Unsolved

### 2.1 Beyond Human Visual & Reasoning Limits

Even when trained observers are allowed unlimited pausing, frame-stepping, slow-motion playback, and zooming, the task must remain practically unsolvable reliably within reasonable time. Five task classes are **not accepted**:

1. **Explicit state collapse:** Difficulty stems solely from playback speed; frame-stepping exposes every intermediate state directly (e.g., an unoccluded Rubik's cube or 15-puzzle—requiring full body occlusion with hands-only kinematics to remain valid).
2. **Routine static perception:** Tasks already solved reliably by static vision models (standard camouflaged object detection, single-ripple source localization, static cable endpoints, routine person Re-ID).
3. **Prior or complexity shortcuts:** Solvable via domain priors or salient complexity disparity rather than genuine visual inference (e.g., visually obvious class contrasts, unequal origami crease density, or inferring contact points from full ball trajectories).
4. **Pseudo hyper-capacity:** Too few targets or salient color/appearance cues (e.g., tracking 6–9 distinctly colored balls).
5. **Solved by classical CV:** Standard-background dense tracking reliably solved by off-the-shelf classical multi-object tracking pipelines.

### 2.2 Frontier Unsolved

- **Baseline gate:** Under strictly airgapped execution (`web_search = 0`), demonstrate failure (`reward = 0`) on **at least 1 flagship frontier model**—`Claude Opus 5.6 xhigh` or `GPT-6.3 Astra xhigh`.
- **Failure attribution:** Provide failure logs and a brief attribution (in the PR description or `authoring/`) confirming the failure stems from visual perception or physical reasoning limits rather than prompt ambiguity, formatting traps, or container timeouts.

---

## 3. Theoretical Solvability & Objective Ground Truth

### 3.1 Well-Posedness & Objective Ground Truth

- **Ideal-observer standard:** Under strictly airgapped execution with no web search or external memory, the files in `/workspace/` and `instruction.md` must contain sufficient, unambiguous information for a deterministic inference chain to uniquely recover ground truth (or fall within a physically justified tolerance).
- **Objective ground truth:** Ground truth must originate from independent objective measurements or complete raw records (physical sensors, official scores, unedited post-cut reveals, calibrated instruments, or authoritative clinical/scientific gold standards). Subjective visual estimates and LLM pseudo-labels are not accepted.

### 3.2 Mandatory PR Section: Solvability Reason

Authors must state the closed inference chain in **3–4 sentences** in the PR description (vague statements such as "obvious upon close inspection" are not accepted; offline visualization scripts or keyframe evidence in `authoring/` are strongly encouraged):

1. **Information source:** Exact frames, spatial regions, or frequency bands carrying the decisive visual or audiovisual cue;
2. **Extraction & derivation:** Signal processing, geometric projection, physical constraint, or state-transition rule used to derive the answer;
3. **Uniqueness & tolerance:** Basis for uniqueness, and for continuous quantities why the pass tolerance exceeds the minimum observation error imposed by resolution and frame rate.

### 3.3 Valid Examples (Closed Inference Chain)

- **Facial video heart-rate estimation (rPPG):** 60 fps subtle periodic RGB skin variations -> track cheek ROI, extract green-channel / chrominance sequence, bandpass filter (0.7–3.5 Hz) to suppress head motion, interpolate spectral peak -> dominant frequency uniquely yields heart rate with ~1 bpm error over a 9 s window, well within the ±3 bpm tolerance against chest-strap ground truth.
- **First-person speed estimation with physical scale anchors:** Visible standard rail gauge or known vehicle width, 100 m / 150 m distance boards (or calibrated reference segments), and exact FPS -> closes global scale ambiguity, track frame-by-frame displacement to differentiate instantaneous speed -> observation error well below ±5% tolerance.

### 3.4 Unsolvable Anti-Patterns & Redesign Directions (Not Accepted)

- **Chaotic fully occluded multi-body acoustic inference** (e.g., predicting final die faces inside an opaque shaken cup): Symmetric rigid bodies under chaotic collisions cannot be inverted uniquely from audio alone. **Redesign:** Use a transparent container or unoccluded high-speed visual state tracking (`II. Hyper-Capacity`).
- **Aliased low-FPS offline audio retrieval** (e.g., identifying a song and 0.5 s timestamp offline from 29 fps water ripples): Nyquist limit at 29 fps is 14.5 Hz, losing primary audio frequencies to aliasing. **Redesign:** Convert to closed-set 1-to-1 cross-modal matching between 6–8 silent clips and shuffled candidate audio via low-frequency energy envelope cross-correlation.
- **Uncalibrated monocular metric depth** (e.g., estimating ±0.3 cm distance from desktop defocus without scale anchors or camera intrinsics): Monocular scale and optical defocus are mathematically underdetermined. **Redesign:** Rectify viewpoint, provide focal length/aperture/sensor parameters plus at least one known physical anchor, and set tolerances consistent with depth-of-field limits.
- **Fully occluded actuator decoding** (e.g., decoding typed text from the back of an opaque phone case where thumbs are completely hidden): Irreversible many-to-one mapping. **Redesign:** Capture a side or top view hiding only screen content while keeping finger trajectories and actuation observable.

---

## 4. Anti-Cheat & Verifier Rigor

### 4.1 Zero Leakage & Non-Visual Shortcut Prevention

- **Media sanitization:** Remove subtitles, watermarks, instrument/counter readouts, post-cut answer reveals, EXIF/GPS metadata, and answer-bearing filenames.
- **Zero-hint prompt & true label randomization:** Use synthetic placeholders in `instruction.md` examples—never real ground-truth values. Randomly shuffle multi-item label orders so no cyclic, alternating, or example-aligned pattern can score credit without inspecting media (confirm a blind prompt-only baseline scores `0`).
- **Airgapped independence:** Tasks must not be solvable via web search for source videos or memorization of public landmarks, celebrities, or music catalogs.

### 4.2 Low Random-Guess Baseline

- Discrete tasks must maintain a random-guess pass probability **`< 5%`**. When per-item option space is small (e.g., binary, 4-class, 1-of-6), bundle multiple independent sub-items under strict all-correct grading.

### 4.3 Verifier Robustness

- **Strict binary scoring `{0, 1}`:** Discrete, multi-item, bijection, and transcription tasks require exact all-items match (case/punctuation normalization may be explicitly declared for transcriptions, with exact word match). Continuous tasks use physically justified tolerances. Every rule in `tests/evaluate.py` must match `instruction.md` verbatim.
- **Four mandatory edge-case checks:**
  1. **Bijection completeness:** Verify submitted keys equal the exact expected key set and mapped values are strictly distinct (never ignore extra keys).
  2. **Key uniqueness:** Reject duplicate JSON keys and key collisions after whitespace stripping so reward is never order-dependent.
  3. **Inclusive boundary precision:** Never round metrics before threshold comparison or misclassify exact inclusive (`<=` / `>=`) boundary hits due to float drift.
  4. **Crash-free malformed handling:** Missing files, empty files, invalid JSON, missing fields, wrong types, and `null`/`NaN`/`Inf` must exit `0` and write `reward = 0`.
