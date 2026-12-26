> **Language / 语言:** **English** | [中文](TASK_DESIGN_zh.md)

# VLE Task Design & Acceptance Criteria

This document defines the content and quality standards for new tasks (`[Task]`) and benchmark audits in **Vision's Last Exam (VLE)**. Once automated CI checks pass, reviewers evaluate submissions against these **4 criteria**. For repository layout, submission commands, and attribution rules, see [CONTRIBUTING.md](../CONTRIBUTING.md).

---

## 1. Clear Positioning: Accurate Domain & Capability, No Reskins

### 1.1 Domain Classification

- **Principle:** Classify by the real-world scientific or application discipline of the target phenomenon, not by the recording device or generic tool (e.g., phone video of tapping watermelons for ripeness belongs in `bio-*`, not `art-*`; matching indoor architectural photos to a floor plan belongs in `geo-*`).
- **Proposing a new domain:** Tasks fitting one of the existing 12 domains must use the exact corresponding prefix. If your task opens a genuinely new domain outside the existing 12 (e.g., astronomy, materials chemistry, robotic manipulation, ocean/meteorology), open an `[Idea]` Issue first to confirm a new prefix before building the PR.

### 1.2 Capability Classification

Classify by the **primary bottleneck that defeats human observers**:

- **I. Micro-Perception:** An individual cue lies beyond human sensory thresholds (too small, faint, fast, microscopic, or millisecond-scale audiovisual offset).
  - **Examples:** `comm-paper-impressions-001` (inkless paper impressions), `med-ultrasound-lesion-001` (lesion tracking in ultrasound sweeps), `art-av-tapdance-sync-001` / `bio-av-horse-gait-sync-001` / `ind-av-lathe-sync-001` (pure audiovisual rhythm alignment).
  - **Common misclassifications:** Engine-fault diagnosis (`ind-machine-fault-av-001`), welding voltage inference (`ind-mig-welding-001`), rolling-shutter guitar pitch decoding (`music-guitar-rollingshutter-001`), and geolocation (`geo-geolocation-001`) invert hidden physical states or locations and belong in **III. Super-Decoding**.
- **II. Hyper-Capacity:** Each individual step or element is doable by a human, but sheer volume, sequence length, multi-layer folding, or dense occlusion overwhelms working memory.
  - **Examples:** `game-jigsaw-reconstruct-001`, `art-origami-crease-001`, `art-papercut-*`, `game-mahjong-shuffle-001` (136-tile shuffle tracking).
  - **Common misclassifications:** Speed, heading, and ball-trajectory dynamics (`trans-f1/rally/rail-speed`, `sport-cueball/snooker/tennis`) are physical inversions rather than capacity bottlenecks and belong in **III. Super-Decoding**.
- **III. Super-Decoding:** Inverting hidden physical quantities, internal states, occluded actions, semantic content, or geographic location from visible/audiovisual surface cues.
  - **Examples:** Hidden-object counting or liquid fill-fraction inversion (`phys-balloon-count-*`, `phys-hidden-prop-av-001`), shake-table resonance (`geo-shaketable-drift-001`), rotary pulley phase (`ind-pulley-phase-001`), odometry/speed, lip reading, silent instrument transcription, and geolocation.

### 1.3 Originality & No Reskins

- **Single criterion:** Does the core visual bottleneck or physical inference mechanism undergo a qualitative change?
- **Rejected (reskins):** Changing only the video source, person, language, or item count while keeping the underlying solving mechanism identical (early `v0.1` multi-variant series remain as frozen baseline items; new community PRs do not accept reskins).
- **Selective review (adjacent tasks):** Same domain with a different physical/visual mechanism (e.g., silent piano key geometry vs. fretless erhu bowing vs. rolling-shutter string standing waves), or a qualitative leap in information deprivation/complexity (e.g., 52-card shuffle -> 136-tile identical-back mahjong shuffle). Crowded categories (especially Capability III) are held to a higher bar.
- **Strongly prioritized:** New domains outside the current 12, or wholly original paradigms within existing domains—especially strengthening **II. Hyper-Capacity** and **I. Micro-Perception**.

---

## 2. Genuine Difficulty: Superhuman & Frontier Unsolved

### 2.1 Intrinsically Hard for Humans

Even when trained observers are allowed unlimited pausing, frame-stepping, slow-motion replay, and zooming, the task must remain practically unsolvable reliably in reasonable time. Five common failure modes are **not accepted**:

1. **Explicit state collapse:** Only hard because the video plays fast; stepping frame-by-frame makes every state trivial (e.g., an unoccluded Rubik's cube or 15-puzzle—requiring full body occlusion with hands-only kinematics to maintain genuine difficulty).
2. **Trivial static perception:** Already solved cleanly by static vision models (standard camouflaged animals, single-ripple source detection, static cable endpoints, standard person Re-ID).
3. **Prior/complexity shortcuts:** Solvable via prior knowledge or obvious complexity disparity rather than genuine perception (e.g., visually trivial class contrasts or full-trajectory ball spin guessing).
4. **Pseudo hyper-capacity:** Too few targets or distinct color/appearance cues (e.g., tracking 6–9 differently colored balls).
5. **Solved by off-the-shelf classical CV:** Standard-background dense tracking already solved reliably by classic MOT pipelines.

### 2.2 Frontier Unsolved

- **Hard gate:** Under airgapped execution (`web_search = 0`), demonstrate failure (`reward = 0`) on **at least 1 flagship frontier model**—`Claude Opus 5.6 xhigh` or `GPT-6.3 Astra xhigh`.
- **Failure attribution required:** Include failure logs and a short breakdown (in the PR description or `authoring/`) confirming the failure stems from visual perception or reasoning limits rather than prompt ambiguity, formatting traps, or container timeouts.

---

## 3. Theoretical Solvability & Objective Ground Truth

### 3.1 Well-Posedness & Objective GT

- **Ideal-observer standard:** Under strictly airgapped execution with no web search or private memory, the supplied files in `/workspace/` and `instruction.md` must contain sufficient, unambiguous information for a deterministic reasoning chain to uniquely recover the ground truth (or fall within a physically justified tolerance).
- **Objective ground truth:** Ground truth must originate from independent measurements or complete raw records (physical sensors, official scores, unedited post-cut reveals, calibrated instruments, or clinical/scientific gold standards). Subjective visual estimates and LLM pseudo-labels are not accepted.

### 3.2 Mandatory PR Section: Solvability Reason

Every new-task PR must explain the closed reasoning chain in **3–4 sentences** (offline visualization scripts or keyframe evidence in `authoring/` are strongly encouraged):

1. **Information source:** Which exact frames, spatial regions, or frequency bands carry the decisive signal;
2. **Extraction & derivation:** What signal processing, geometric projection, physical constraint, or state-transition rule extracts the answer;
3. **Uniqueness & tolerance:** Why the solution is unique, and for continuous quantities why the pass tolerance exceeds the minimum observation error imposed by resolution/frame rate.

### 3.3 Good Examples (Hard at First Glance, Closed Chain)

- **Facial video heart-rate estimation (rPPG):** 60 fps subtle periodic RGB skin variations -> track cheek ROI, extract green-channel / chrominance sequence, bandpass filter (0.7–3.5 Hz) to suppress motion, interpolate spectral peak -> unique dominant frequency gives ~1 bpm error over a 9 s window, well within the ±3 bpm tolerance against chest-strap GT.
- **First-person speed estimation with physical scale anchors:** Visible standard rail gauge or known vehicle width + 100 m / 150 m braking boards (or calibrated reference passes) + exact FPS -> closes global scale ambiguity, track frame-by-frame displacement to differentiate speed -> observation error well below ±5% tolerance.

### 3.4 Unsolvable Anti-Patterns & How to Redesign (Rejected)

- **Chaotic fully occluded multi-body acoustic guessing** (e.g., guessing final die faces inside an opaque shaken cup): Symmetric rigid bodies under chaotic collisions cannot be inverted uniquely from audio alone. **Redesign:** Use a transparent container or open high-speed visual tracking (`II. Hyper-Capacity`).
- **Aliased low-FPS open-set retrieval** (e.g., naming a song and 0.5 s timestamp from 29 fps water ripples offline): Nyquist limit at 29 fps is 14.5 Hz, losing melody and vocal frequencies. **Redesign:** Convert to closed-set 1-to-1 cross-modal matching between 6–8 silent clips and shuffled candidate audio via low-frequency envelope cross-correlation.
- **Uncalibrated monocular metric depth** (e.g., estimating ±0.3 cm distance from desktop defocus with no scale anchor or camera intrinsics): Monocular scale and defocus are mathematically underdetermined. **Redesign:** Supply focal length/aperture/sensor specs plus at least one known physical anchor, and set tolerances consistent with depth-of-field limits.
- **Fully occluded actuator decoding** (e.g., decoding typed text from the back of an opaque phone case where thumbs are completely hidden): Irreversible many-to-one mapping. **Redesign:** Capture a side or top view where finger trajectories remain observable while hiding only the screen content.

---

## 4. Anti-Cheat & Verifier Rigor

### 4.1 Zero Leakage & Anti-Shortcut Guarantees

- **Clean media:** Strip subtitles, watermarks, instrument/counter readouts, post-cut answer reveals, EXIF/GPS metadata, and answer-bearing filenames.
- **Zero-hint prompt & true label randomization:** Use synthetic placeholders in `instruction.md` examples—never real ground-truth values. Randomly shuffle multi-item label orders so no cyclic, alternating, or example-aligned rule can score full credit without opening the media (confirm a blind prompt-only baseline scores `0`).
- **Airgapped integrity:** Do not rely on retrievable source videos or memorized public landmarks, celebrities, or songs to bypass visual reasoning.

### 4.2 Low Random-Guess Baseline

- Discrete tasks should keep random-guess pass probability **`< 5%`**. When per-item label cardinality is small (e.g., binary, 4-class, 1-of-6), bundle enough independent sub-items under strict all-correct grading.

### 4.3 Verifier Robustness & Edge-Case Checklist

- **Strict binary `{0, 1}`:** Discrete, multi-item, bijection, and transcription tasks require exact all-items match (case/punctuation normalization may be explicitly defined for transcriptions). Continuous tasks use physically justified tolerances. Every rule enforced in `tests/evaluate.py` must be stated verbatim in `instruction.md`.
- **Four mandatory edge-case checks:**
  1. **Complete bijections:** Verify submitted keys equal the exact expected key set and values are strictly distinct (reject extra or missing entries).
  2. **No duplicate or whitespace-colliding keys:** Reject duplicate JSON keys and key collisions after whitespace stripping so reward is never order-dependent.
  3. **Exact inclusive thresholds:** Never round metrics before threshold comparison or flip inclusive (`<=` / `>=`) boundaries due to float drift.
  4. **Crash-free malformed handling:** Missing files, empty files, bad JSON, missing fields, wrong types, and `null`/`NaN`/`Inf` must exit `0` and write `reward = 0`.
