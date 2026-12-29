<div align="center">

<h1>Vision's Last Exam</h1>

<p><strong>Can frontier models see, track and decode what trained observers miss?</strong></p>

<p>
  <a href="https://vision-last-exam.github.io/"><img src="https://img.shields.io/badge/Website-Project%20Page-1f6feb?style=flat-square" alt="Project Page"></a>
  <a href="https://vision-last-exam.github.io/leaderboard/"><img src="https://img.shields.io/badge/Leaderboard-Live%20Results-0969da?style=flat-square" alt="Leaderboard"></a>
  <a href="https://huggingface.co/datasets/vision-last-exam/vle-assets"><img src="https://img.shields.io/badge/Hugging%20Face-vle--assets-ffd21e?style=flat-square&logo=huggingface&logoColor=black" alt="Hugging Face Assets"></a>
  <a href="https://harborframework.com/"><img src="https://img.shields.io/badge/Harbor-1.4-2da44e?style=flat-square" alt="Harbor 1.4"></a>
  <a href="https://github.com/vision-last-exam/vision-last-exam/releases/tag/v0.1.1"><img src="https://img.shields.io/badge/Release-v0.1.1%20(Frozen)-0969da?style=flat-square" alt="v0.1.1 Pre-release"></a>
  <a href="tasks/README.md"><img src="https://img.shields.io/badge/Tasks-122%20(v0.1)-8250df?style=flat-square" alt="122 Tasks (v0.1)"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-6e7781?style=flat-square" alt="MIT License"></a>
</p>

<p>
  <strong>English</strong> | <a href="README_zh.md">中文</a> &nbsp;·&nbsp;
  <a href="#main-results">Results</a> &nbsp;·&nbsp;
  <a href="#repository-layout--quick-start">Quick Start</a> &nbsp;·&nbsp;
  <a href="tasks/README.md">Task Suite (122)</a> &nbsp;·&nbsp;
  <a href="#contributing">Call for v0.2 Tasks</a> &nbsp;·&nbsp;
  <a href="#community">Community</a>
</p>

<img src="media/overview.png" width="96%" alt="Vision's Last Exam overview: 122 native multimodal tasks across 12 domains and 3 visual capabilities (34 Micro-Perception, 18 Hyper-Capacity, 70 Super-Decoding)">

</div>

**Vision's Last Exam (VLE)** is a native multimodal benchmark testing whether frontier coding and multimodal agents can achieve **Superhuman Visual Intelligence**—detecting subtle spatiotemporal signals, tracking high-capacity motion, and inferring hidden causes and states from visible clues where even trained human observers fail.

Release `v0.1` packages **122 standardized [Harbor 1.4](https://harborframework.com/) tasks** spanning **12 domains** (**77** silent videos with audio physically stripped, **30** synchronized audio-visual recordings, and **15** specialized multi-image suites). Every task is grounded in 100% objective measurements (physical sensors, precision scales, clinical diagnoses, industrial pixel masks, DNA barcoding, native acoustics, or unedited live captures), scored with a strict binary `{0, 1}` verifier, and backed by verified `oracle` solutions (**122 / 122** pass) and privacy-by-design framing (**108** strict zero-face, **11** public-media exceptions, **3** physiological signal tasks).

> [!IMPORTANT]
> **Call for `v0.2` Tasks & Paper Co-Authorship (Cutoff: Jan 10, 2027, 12:00 PM UTC+8):**
> We are actively accepting community tasks for `v0.2`. High-quality contributions submitted before the cutoff that pass `2 / 2` review and ship in the official release qualify for **paper co-authorship** (`>= 3.0` points, or via domain review / core infra). See [Contributing](#contributing), [Submission Guide](docs/CONTRIBUTING.md), and [Task Design Criteria](docs/TASK_DESIGN.md).

## News

- **`[2026-12-28]`** Published the frozen [`v0.1.1` pre-release](https://github.com/vision-last-exam/vision-last-exam/releases/tag/v0.1.1) — `main` stays frozen at 122 tasks for exact baseline reproducibility (known early bugs are tracked and fixed on `v0.2`).
- **`[2026-12-28]`** Opened the active [`v0.2` pre-release branch](https://github.com/vision-last-exam/vision-last-exam/tree/v0.2) — the first batch of community new tasks and `task-fix` patches is already merged; all approved fixes and new tasks now ship into `v0.2`.
- **`[2026-12-23]`** Released **Vision's Last Exam (`v0.1`)** with 122 Harbor 1.4 tasks and 10 frontier model evaluations on the [live leaderboard](https://vision-last-exam.github.io/leaderboard/).

## Main Results

We evaluate **10 frontier models** across all **122 tasks** under a shared **High-effort, strictly airgapped** setting (`web_search = 0`). Scores report **pass rate (%)** with binary `{0, 1}` grading (timeouts count as `0`). Best score per column is in **bold**. See the [interactive leaderboard](https://vision-last-exam.github.io/leaderboard/) for live updates.

| Model | Effort | Overall (122) | Micro-Perception (34) | Hyper-Capacity (18) | Super-Decoding (70) |
| :--- | :---: | ---: | ---: | ---: | ---: |
| **GPT-6.3 Astra** | High | **34.4** | **32.4** | **50.0** | **31.4** |
| **GPT-6.1 Sol** | High | 18.9 | 29.4 | 33.3 | 10.0 |
| **DeepSeek-V4.1-1214** | High | 18.0 | 29.4 | 27.8 | 10.0 |
| **Gemini-4-Neon** | High | 18.0 | 11.8 | 22.2 | 20.0 |
| **Kimi-K3.2-Flash** | High | 14.8 | 17.6 | 27.8 | 10.0 |
| **MiniMax-M4** | High | 11.5 | 20.6 | 22.2 | 4.3 |
| **Claude-Opus-5-6**\* | High | 9.8\* | 11.8 | 0.0 | 11.4 |
| **Qwen4-Max** | High | 9.8 | 8.8 | 16.7 | 8.6 |
| **GPT-5.6 Sol** | High | 9.8 | 11.8 | 11.1 | 8.6 |
| **DeepSeek-V4.1-1017** | High | 9.0 | 17.6 | 16.7 | 2.9 |

> \* **Note on Claude-Opus-5-6:** `80 / 122` tasks hit the 90-minute timeout (counted as `0`). Full API/proxy logs were audited and confirmed zero API, rate-limit, or infrastructure errors; timeouts stem strictly from low token efficiency and excessive per-turn thinking latency under `High` effort (pass rate on the `42` tasks completed in time is `28.6%`, `12 / 42`).

**Key Findings:**

- **Large frontier headroom:** Even the leading model (**GPT-6.3 Astra**) solves only **34.4%** of VLE, while the other nine score **9.0%–18.9%**, leaving nearly two-thirds of the benchmark unsolved.
- **Steepest bottleneck on Super-Decoding:** Across the 70 **Super-Decoding** tasks, non-leading models stall at **2.9%–20.0%** (vs. **8.8%–29.4%** on Micro-Perception and **0.0%–33.3%** on Hyper-Capacity), whereas **GPT-6.3 Astra** separates itself by leading all three axes (**32.4%** Micro-Perception, **50.0%** Hyper-Capacity, and **31.4%** Super-Decoding).

## Benchmark Overview

VLE organizes its **122 tasks** along **3 visual capabilities** and **12 real-world domains**:

### Visual Capabilities

| Capability | Tasks | Silent Video | Audio-Visual | Multi-Image |
| :--- | :---: | :---: | :---: | :---: |
| **I. Micro-Perception** | **34** | 15 | 8 | 11 |
| **II. Hyper-Capacity** | **18** | 16 | 0 | 2 |
| **III. Super-Decoding** | **70** | 46 | 22 | 2 |
| **Total** | **122** | **77** | **30** | **15** |

### Domain Coverage (12 Domains · `{domain}-{task}-{nnn}`)

| Domain | Prefix | Tasks | Share | Silent Video | Audio-Visual | Multi-Image |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Physical sciences** | `phys-*` | **13** | 10.7% | 8 | 4 | 1 |
| **Medicine** | `med-*` | **11** | 9.0% | 6 | 1 | 4 |
| **Biology** | `bio-*` | **8** | 6.6% | 4 | 3 | 1 |
| **Industry** | `ind-*` | **8** | 6.6% | 1 | 5 | 2 |
| **Earth & architecture** | `geo-*` | **10** | 8.2% | 4 | 2 | 4 |
| **Transport & aerospace** | `trans-*` | **10** | 8.2% | 10 | 0 | 0 |
| **Sports** | `sport-*` | **5** | 4.1% | 3 | 2 | 0 |
| **Games & puzzles** | `game-*` | **14** | 11.5% | 10 | 4 | 0 |
| **Music & acoustics** | `music-*` | **12** | 9.8% | 11 | 1 | 0 |
| **Arts & media** | `art-*` | **7** | 5.7% | 4 | 2 | 1 |
| **Language & HCI** | `comm-*` | **18** | 14.8% | 16 | 2 | 0 |
| **Forensics** | `forensics-*` | **6** | 4.9% | 0 | 4 | 2 |
| **Total** | **12 Domains** | **122** | **100.0%** | **77** | **30** | **15** |

## Repository Layout & Quick Start

```text
vision-last-exam/
├── LICENSE                      MIT License (evaluation scripts & documentation)
├── CITATION.cff                 Machine-readable citation & HF asset metadata
├── AGENTS.md                    Coding-agent rules & submission checklist
├── README.md / README_zh.md     Bilingual benchmark overview & results
├── registry.json                Frozen v0.1 baseline manifest (122 tasks + tree hashes)
├── docs/                        Contributing, task design & acceptance guides (EN / ZH)
├── scripts/                     Task validator, stats checker & HF large-asset staging
├── media/overview.png           Benchmark hero overview figure
└── tasks/                       122 standardized Harbor 1.4 tasks (<domain>-<task>-<nnn>/)
    ├── README.md / README_zh.md Detailed technical specs, provenance & licenses
    └── <domain>-<task>-<nnn>/
        ├── task.toml            Harbor 1.4 manifest (domain, capability, source_id, source_license)
        ├── instruction.md       Zero-hint prompt & exact /workspace/answer.json schema
        ├── environment/         Dockerfile (python:3.11-slim) + sanitized assets -> /workspace/
        ├── solution/solve.sh    Verified Oracle reference solution (122/122 reward = 1)
        └── tests/               test.sh, deterministic binary evaluate.py, objective gt.json
```

All tasks follow the standard [Harbor 1.4](https://harborframework.com/) contract and can be verified locally with Docker:

```bash
# 1. Blobless clone (avoids downloading all v0.1 media upfront)
git clone --filter=blob:none https://github.com/vision-last-exam/vision-last-exam.git
cd vision-last-exam

# 2. Install the pinned Harbor CLI (see .github/harbor-version)
uv tool install "harbor==0.31.0"   # or: pip install "harbor==0.31.0"

# 3. Validate task metadata and verify Oracle / Nop baselines (no model API required)
python3 scripts/validate_tasks.py tasks/med-brain-mri-tumor-001
harbor run -p tasks/med-brain-mri-tumor-001 --agent oracle   # must score 1.0
harbor run -p tasks/med-brain-mri-tumor-001 --agent nop      # must score 0.0

# 4. Verify all 122 tasks
harbor run -p tasks/ --agent oracle -n 4
```

- **Branches & Releases:** Stay on `main` (or tag [`v0.1.1`](https://github.com/vision-last-exam/vision-last-exam/releases/tag/v0.1.1)) to reproduce the frozen 122-task `v0.1` leaderboard; run `git checkout v0.2` to explore the latest merged bug fixes and community `v0.2` tasks.
- **Strict Binary Grading:** Every verifier writes discrete `0` or `1` to `/logs/verifier/reward.txt` (exact all-items pass for matching, classification, ordering, and multi-item tasks) and logs continuous diagnostics to `/logs/verifier/report.json`.
- **Airgapped Evaluation:** `task.toml` keeps `network_mode = "public"` for Harbor/OpenSandbox scheduling compatibility; benchmark evaluations run under strict network isolation (`egress-profile: inference-only` or Docker `--internal`) with web search/fetch disabled.
- **Large Assets (`> 30 MiB`):** New tasks exceeding `30 MiB` host media on Hugging Face ([`vision-last-exam/vle-assets`](https://huggingface.co/datasets/vision-last-exam/vle-assets)) via `scripts/stage_large_assets.py` with SHA-256 verification at image build time.

## Task List (122 Tasks)

Browse by visual capability below, or see [tasks/README.md](tasks/README.md) for complete media specs, privacy policies, and provenance.

<details>
<summary><strong>I. Micro-Perception</strong> (34 tasks)</summary>

| Task ID | Domain | Modality | Task Description |
| :--- | :--- | :---: | :--- |
| [`art-av-desync-001`](tasks/art-av-desync-001/instruction.md) | Arts & media | Audio-Visual | Sub-second audiovisual desynchronization calibration (exact signed millisecond audio offset) across 6 studio-lit mechanical keystroke clips in a single unified video |
| [`art-av-tapdance-sync-001`](tasks/art-av-tapdance-sync-001/instruction.md) | Arts & media | Audio-Visual | Match 5 silent real-camera videos from the same visual category to their 5 shuffled native 44.1 kHz audio recordings via temporal event synchronization. |
| [`bio-av-horse-gait-sync-001`](tasks/bio-av-horse-gait-sync-001/instruction.md) | Biology | Audio-Visual | Match 5 silent outdoor equine gait videos to their 5 shuffled native 44.1 kHz hoofbeat audio recordings via cross-modal temporal rhythm synchronization. |
| [`bio-bioscan-cryptic-001`](tasks/bio-bioscan-cryptic-001/instruction.md) | Biology | Multi-Image | Few-shot DNA-barcoded cryptic insect species microscopic ultra-fine-grained discrimination |
| [`bio-bird-source-001`](tasks/bio-bird-source-001/instruction.md) | Biology | Audio-Visual | Bind 12 specified avian vocalization events in a 30-second outdoor video of two conspecific black crows to the exact calling individual (left or right). |
| [`bio-canine-attack-anticipation-001`](tasks/bio-canine-attack-anticipation-001/instruction.md) | Biology | Silent Video | Predict whether 8 distinct dogs undergoing standardized Assess-a-Hand food-bowl guarding evaluations will snap/bite or remain calm within 0.4-2.0s after early pre-strike truncation (4 attack_snap + 4 no_attack). |
| [`bio-rhesus-microexpr-001`](tasks/bio-rhesus-microexpr-001/instruction.md) | Biology | Silent Video | Classify 12 silent 2.70s Cayo Santiago rhesus macaque telephoto clips into 4 ethological micro-expression classes (aggressive threat, affiliative lipsmack, submissive fear grimace, neutral/non-social oral hard negatives). |
| [`comm-paper-impressions-001`](tasks/comm-paper-impressions-001/instruction.md) | Language & HCI | Silent Video | Recover the line layout and selected handwriting from impressions on underlying sheets of ruled paper |
| [`forensics-av-forgery-001`](tasks/forensics-av-forgery-001/instruction.md) | Forensics | Audio-Visual | Audio-visual phoneme-viseme forensic authentication across 8 studio clips (4 authentic vs 4 same-speaker studio dubbing forgeries) |
| [`forensics-ballistics-match-001`](tasks/forensics-ballistics-match-001/instruction.md) | Forensics | Multi-Image | Forensic firearm attribution of 12 randomly rotated, headstamp-masked cartridge case breech-face reflectance microscopy images under ring and oblique side illumination against 4 same-model reference firearms |
| [`forensics-foley-mismatch-001`](tasks/forensics-foley-mismatch-001/instruction.md) | Forensics | Audio-Visual | Distinguish authentic synchronous object sounds from onset-aligned mismatched-material Foley swaps across 10 studio macro clips. |
| [`forensics-forensic-splicing-001`](tasks/forensics-forensic-splicing-001/instruction.md) | Forensics | Multi-Image | Superhuman forensic localization of subtle (1.5%-7.2% area) digitally spliced structures and roads across 9 overhead 1024x1024 satellite photographs |
| [`geo-disaster-damage-001`](tasks/geo-disaster-damage-001/instruction.md) | Earth & architecture | Multi-Image | Assess pre/post-disaster Maxar satellite imagery pairs for 12 target buildings across 4 FEMA ordinal damage severity levels (no-damage, minor-damage, major-damage, destroyed). |
| [`geo-petrography-xpl-001`](tasks/geo-petrography-xpl-001/instruction.md) | Earth & architecture | Multi-Image | Cross-polarized (XPL) microscope eyepiece localization and stage-rotation recovery against plane-polarized (PPL) rock thin-section overviews |
| [`ind-av-lathe-sync-001`](tasks/ind-av-lathe-sync-001/instruction.md) | Industry | Audio-Visual | Match 6 silent real-camera industrial lathe/machining workshop videos to their 6 shuffled native 44.1 kHz audio recordings via temporal spindle and tool-contact synchronization. |
| [`ind-mvtec-defect-001`](tasks/ind-mvtec-defect-001/instruction.md) | Industry | Multi-Image | High-resolution 1024x1024 industrial macro inspection and sub-millimeter defect localization on multi-core cables and TO-92 transistors (MVTec AD) |
| [`ind-pcb-defect-001`](tasks/ind-pcb-defect-001/instruction.md) | Industry | Multi-Image | Ultra-high-resolution industrial PCB micro-defect classification and pixel localization across 6 factory circuit boards (~6-7 MP macro photography) |
| [`ind-solder-reflow-001`](tasks/ind-solder-reflow-001/instruction.md) | Industry | Silent Video | High-magnification Keyence VHX-7000 optical microscopy diagnosis of 10 SMT/through-hole micro-soldering & reflow defect clips across gull-wing, QFN, and through-hole packages |
| [`med-brain-mri-tumor-001`](tasks/med-brain-mri-tumor-001/instruction.md) | Medicine | Multi-Image | Classify 12 multi-plane clinical brain MRI slices across glioma, meningioma, pituitary tumor, and normal controls. |
| [`med-cardiac-mri-001`](tasks/med-cardiac-mri-001/instruction.md) | Medicine | Silent Video | Blind clinical 5-class cardiac pathology diagnosis across 10 anonymized hospital 4D short-axis Cardiac Cine MRI videos (MICCAI ACDC) |
| [`med-chest-xray-001`](tasks/med-chest-xray-001/instruction.md) | Medicine | Multi-Image | Classify 12 high-resolution clinical chest radiographs into bacterial pneumonia, viral pneumonia, or normal. |
| [`med-ctpa-localize-001`](tasks/med-ctpa-localize-001/instruction.md) | Medicine | Silent Video | Localize intravascular filling defects across scrolling CT angiography views |
| [`med-dermoscopy-lesion-001`](tasks/med-dermoscopy-lesion-001/instruction.md) | Medicine | Multi-Image | Blind clinical 6-class dermoscopy skin lesion pathology diagnosis across 12 standardized cases |
| [`med-ecg-auscultation-001`](tasks/med-ecg-auscultation-001/instruction.md) | Medicine | Audio-Visual | Joint cardiac rhythm classification and anatomical contraction-to-auscultation heart-sound physiological phase synchronization verification (surface ECG waveform occluded) across 8 clinical simulation clips |
| [`med-fundus-dr-001`](tasks/med-fundus-dr-001/instruction.md) | Medicine | Multi-Image | Blind clinical 5-grade Diabetic Retinopathy staging across 10 balanced retinal fundus photographs |
| [`med-respiration-rate-001`](tasks/med-respiration-rate-001/instruction.md) | Medicine | Silent Video | Count visible breaths during one minute of quiet sitting |
| [`med-rppg-recovery-001`](tasks/med-rppg-recovery-001/instruction.md) | Medicine | Silent Video | Estimate six chest-strap heart rate averages from moving facial video during active recovery |
| [`med-rppg-seated-001`](tasks/med-rppg-seated-001/instruction.md) | Medicine | Silent Video | Estimate three chest-strap heart rate averages from a seated speaker in motion |
| [`med-ultrasound-lesion-001`](tasks/med-ultrasound-lesion-001/instruction.md) | Medicine | Silent Video | Dynamic uterine fibroid lesion bounding-box tracking across 4 real hospital pelvic ultrasound video sweeps (768x576) |
| [`phys-tempnoise-read-001`](tasks/phys-tempnoise-read-001/instruction.md) | Physical sciences | Silent Video | Reading a 6-character alphanumeric code hidden in kinetic-coherence dynamic white noise |
| [`sport-tt-spin-001`](tasks/sport-tt-spin-001/instruction.md) | Sports | Silent Video | Deceptive table tennis serve spin prediction (topspin vs backspin) across eight normal-speed serves |
| [`trans-superzoom-text-001`](tasks/trans-superzoom-text-001/instruction.md) | Transport & aerospace | Silent Video | Extreme-distance low-pixel multi-frame super-resolution text recovery |
| [`trans-superzoom-text-002`](tasks/trans-superzoom-text-002/instruction.md) | Transport & aerospace | Silent Video | Multi-frame registration recovery from a distant light airplane |
| [`trans-superzoom-text-003`](tasks/trans-superzoom-text-003/instruction.md) | Transport & aerospace | Silent Video | Multi-frame registration recovery from a distant glider |

</details>

<details>
<summary><strong>II. Hyper-Capacity</strong> (18 tasks)</summary>

| Task ID | Domain | Modality | Task Description |
| :--- | :--- | :---: | :--- |
| [`art-camera-revisit-001`](tasks/art-camera-revisit-001/instruction.md) | Arts & media | Silent Video | Check which inspection positions a handheld camera revisited on a second pass |
| [`art-origami-crease-001`](tasks/art-origami-crease-001/instruction.md) | Arts & media | Multi-Image | Complexity-matched & symmetry-matched single-sheet origami crease pattern to 3D folded sculpture bijective inverse decoding |
| [`art-papercut-count-001`](tasks/art-papercut-count-001/instruction.md) | Arts & media | Silent Video | Predict the number of detached products after two rounds of folding and cutting |
| [`art-papercut-pattern-001`](tasks/art-papercut-pattern-001/instruction.md) | Arts & media | Silent Video | Reconstruct the repeated motif from folded cuts and a punch |
| [`art-papercut-pattern-002`](tasks/art-papercut-pattern-002/instruction.md) | Arts & media | Silent Video | Reconstruct the center, border and connections of a folded cutout |
| [`bio-cell-tracking-001`](tasks/bio-cell-tracking-001/instruction.md) | Biology | Silent Video | Continuous live-cell migration tracking of 6 deforming U373 glioblastoma cells across 115 phase-contrast microscopy frames |
| [`bio-shoal-align-001`](tasks/bio-shoal-align-001/instruction.md) | Biology | Silent Video | Align a moving shoal across two unsynchronized edits of a dual-camera recording |
| [`game-15puzzle-blind-001`](tasks/game-15puzzle-blind-001/instruction.md) | Games & puzzles | Silent Video | Ultra-high-speed 15-Puzzle blind discrete sliding tile state tracking |
| [`game-15puzzle-rapid-001`](tasks/game-15puzzle-rapid-001/instruction.md) | Games & puzzles | Silent Video | Blind tracking of a rapidly manipulated physical 15-puzzle |
| [`game-card-position-001`](tasks/game-card-position-001/instruction.md) | Games & puzzles | Silent Video | Track a card through the shuffle |
| [`game-card-position-002`](tasks/game-card-position-002/instruction.md) | Games & puzzles | Silent Video | Track a card through the shuffle |
| [`game-card-shuffle-001`](tasks/game-card-shuffle-001/instruction.md) | Games & puzzles | Silent Video | Full-deck playing card shuffle identity tracking |
| [`game-jigsaw-reconstruct-001`](tasks/game-jigsaw-reconstruct-001/instruction.md) | Games & puzzles | Silent Video | Recover the final cells and quarter-turns of selected loose physical jigsaw pieces. |
| [`game-mahjong-shuffle-001`](tasks/game-mahjong-shuffle-001/instruction.md) | Games & puzzles | Silent Video | Full-set 136-tile manual mahjong shuffle identity tracking |
| [`game-marble-collision-001`](tasks/game-marble-collision-001/instruction.md) | Games & puzzles | Silent Video | Early-truncated 10-body marble arena collision surviving count prediction |
| [`game-rubik-blind-001`](tasks/game-rubik-blind-001/instruction.md) | Games & puzzles | Silent Video | 3D non-Abelian Rubik's cube blind state tracking with 100% cube-body occlusion (hands-only kinematic tracking) |
| [`geo-floorplan-tour-001`](tasks/geo-floorplan-tour-001/instruction.md) | Earth & architecture | Silent Video | Cross-modal 1-to-1 matching between 8 silent first-person indoor building walkthrough videos and 12 randomly rotated unlabeled architectural floor plans (including 4 near-isomorphic distractors) |
| [`geo-multicam-layout-001`](tasks/geo-multicam-layout-001/instruction.md) | Earth & architecture | Multi-Image | Bijective spatial matching between 6 uncalibrated wide-baseline indoor DSLR photographs and 6 labeled camera station pins/orientations on a laser-scanned architectural floor plan |

</details>

<details>
<summary><strong>III. Super-Decoding</strong> (70 tasks)</summary>

| Task ID | Domain | Modality | Task Description |
| :--- | :--- | :---: | :--- |
| [`bio-watermelon-ripeness-001`](tasks/bio-watermelon-ripeness-001/instruction.md) | Biology | Audio-Visual | Audio-visual ripeness classification of 6 field watermelons from synchronized hand-tap kinematics and acoustic cavity resonance |
| [`comm-airwrite-kanji-001`](tasks/comm-airwrite-kanji-001/instruction.md) | Language & HCI | Silent Video | Recover five handwritten Han characters from finger motion in the air |
| [`comm-cw-keyer-001`](tasks/comm-cw-keyer-001/instruction.md) | Language & HCI | Silent Video | Silent International Morse Code (CW) message decoding from macro dual-lever iambic paddle finger and contact-arm micro-motion (~19.2 WPM) |
| [`comm-lipread-address-en-001`](tasks/comm-lipread-address-en-001/instruction.md) | Language & HCI | Silent Video | Silent continuous English lip reading from a public address |
| [`comm-lipread-address-fr-001`](tasks/comm-lipread-address-fr-001/instruction.md) | Language & HCI | Silent Video | Silent continuous French lip reading from a public address |
| [`comm-lipread-debate-001`](tasks/comm-lipread-debate-001/instruction.md) | Language & HCI | Silent Video | Silent fast-paced Mandarin Chinese lip reading from public debate |
| [`comm-lipread-jp-001`](tasks/comm-lipread-jp-001/instruction.md) | Language & HCI | Silent Video | Silent natural-speed Japanese lip reading from public TV drama |
| [`comm-lipread-news-001`](tasks/comm-lipread-news-001/instruction.md) | Language & HCI | Silent Video | Silent Mandarin Chinese lip reading from public broadcast |
| [`comm-lipread-ted-en-001`](tasks/comm-lipread-ted-en-001/instruction.md) | Language & HCI | Silent Video | Silent natural-speed English lip reading from public TED talk |
| [`comm-lipread-vertical-zh-001`](tasks/comm-lipread-vertical-zh-001/instruction.md) | Language & HCI | Silent Video | Silent natural-speed Mandarin lip reading from vertical news video |
| [`comm-morse-paddle-001`](tasks/comm-morse-paddle-001/instruction.md) | Language & HCI | Silent Video | Silent visual decoding of 12 International Morse Code characters keyed via Iambic Mode B dual-paddle squeeze keying from fixed 30fps hand close-ups |
| [`comm-penbarrel-audio-001`](tasks/comm-penbarrel-audio-001/instruction.md) | Language & HCI | Audio-Visual | Recover the handwriting |
| [`comm-penbarrel-audio-002`](tasks/comm-penbarrel-audio-002/instruction.md) | Language & HCI | Audio-Visual | Recover the handwriting |
| [`comm-pentail-write-001`](tasks/comm-pentail-write-001/instruction.md) | Language & HCI | Silent Video | Hidden cursive English handwriting recovery solely from lower pen-barrel and hand kinematics |
| [`comm-phone-back-001`](tasks/comm-phone-back-001/instruction.md) | Language & HCI | Silent Video | Recover the phone entry |
| [`comm-phone-back-002`](tasks/comm-phone-back-002/instruction.md) | Language & HCI | Silent Video | Recover the phone entry |
| [`comm-qwerty-blind-001`](tasks/comm-qwerty-blind-001/instruction.md) | Language & HCI | Silent Video | High-speed silent blind QWERTY mechanical keyboard typing decoding |
| [`comm-signlang-news-001`](tasks/comm-signlang-news-001/instruction.md) | Language & HCI | Silent Video | Continuous Chinese Sign Language (CSL) translation from public TV broadcast |
| [`forensics-coin-ping-001`](tasks/forensics-coin-ping-001/instruction.md) | Forensics | Audio-Visual | Physical precious-metal coin acoustic ping authentication distinguishing 4 genuine silver coins from 4 counterfeit base-metal replicas |
| [`forensics-keystroke-acoustic-001`](tasks/forensics-keystroke-acoustic-001/instruction.md) | Forensics | Audio-Visual | Recover 15 random English words typed on an occluded mechanical keyboard using a 14-word acoustic calibration segment, 48 kHz keystroke audio, and lower wrist-edge cues. |
| [`game-dice-cup-001`](tasks/game-dice-cup-001/instruction.md) | Games & puzzles | Audio-Visual | Predict the final upper face |
| [`game-dice-cup-002`](tasks/game-dice-cup-002/instruction.md) | Games & puzzles | Audio-Visual | Predict the final upper face |
| [`game-dice-cup-003`](tasks/game-dice-cup-003/instruction.md) | Games & puzzles | Audio-Visual | Predict the final upper faces |
| [`game-dice-cup-004`](tasks/game-dice-cup-004/instruction.md) | Games & puzzles | Audio-Visual | Predict the final upper faces by die type |
| [`game-hitbox-combo-001`](tasks/game-hitbox-combo-001/instruction.md) | Games & puzzles | Silent Video | Match 8 silent 60fps overhead HitBox all-button fighting-game handcam clips (zero LEDs, uniform 3.60s duration) to 12 candidate combo-trial recipes (8 matches + 4 distractors) |
| [`geo-blast-distance-001`](tasks/geo-blast-distance-001/instruction.md) | Earth & architecture | Audio-Visual | Acoustic-visual propagation ranging (in meters) across 6 real-time distant quarry blast, demolition, and volcanic eruption field recordings |
| [`geo-geoloc-dslr-001`](tasks/geo-geoloc-dslr-001/instruction.md) | Earth & architecture | Multi-Image | Zero-text, zero-landmark global geological and terrain geolocation from 5 EXIF-stripped 2048px original DSLR photographs across 5 continents |
| [`geo-geolocation-001`](tasks/geo-geolocation-001/instruction.md) | Earth & architecture | Silent Video | Geolocate the camera in a rainy parking area from a silent handheld video |
| [`geo-hydraulic-jump-001`](tasks/geo-hydraulic-jump-001/instruction.md) | Earth & architecture | Silent Video | Order 7 laboratory open-channel hydraulic jumps by inflow Froude number (Fr1 = 2.71-10.0) and invert conjugate depth ratios via Belanger's equation. |
| [`geo-shaketable-drift-001`](tasks/geo-shaketable-drift-001/instruction.md) | Earth & architecture | Silent Video | Ordering 7 shuffled SDOF shake-table runs by excitation frequency, estimating each run's Hz, and identifying the resonance run of each model building |
| [`geo-tile-hollow-001`](tasks/geo-tile-hollow-001/instruction.md) | Earth & architecture | Audio-Visual | Tool-conditioned audio-visual classification of 10 ceramic floor/patio tile tapping clips as solid bonded vs hollow debonded |
| [`ind-composite-tap-001`](tasks/ind-composite-tap-001/instruction.md) | Industry | Audio-Visual | Spatial-acoustic NDT coin-tap inspection of an aircraft composite wing to classify 8 unmarked surface coordinates as solid bonded vs hollow/delaminated |
| [`ind-machine-fault-av-001`](tasks/ind-machine-fault-av-001/instruction.md) | Industry | Audio-Visual | Audio-visual mechanical fault diagnosis from open-engine-bay 48 kHz real-camera footage with matched post-repair normal controls |
| [`ind-mig-welding-001`](tasks/ind-mig-welding-001/instruction.md) | Industry | Audio-Visual | Audio-visual GMAW (MIG) welding arc diagnostics classifying 8 meter-cropped live welds across three instrumented arc-voltage regimes |
| [`ind-pulley-phase-001`](https://github.com/vision-last-exam/vision-last-exam/blob/v0.1.1/tasks/ind-pulley-phase-001/instruction.md) (retired in v0.2) | Industry | Audio-Visual | Audio-visual rotary fault diagnostics to infer rotation direction, clicks-per-revolution harmonic order, lug trigger phase mod 72 deg, and instantaneous RPM across 5 strokes |
| [`music-erhu-silent-001`](tasks/music-erhu-silent-001/instruction.md) | Music & acoustics | Silent Video | Silent fretless erhu visual-to-note transcription |
| [`music-guitar-rollingshutter-001`](tasks/music-guitar-rollingshutter-001/instruction.md) | Music & acoustics | Silent Video | Silent guitar pitch sequence transcription from rolling-shutter string standing waves |
| [`music-guitar-tab-001`](tasks/music-guitar-tab-001/instruction.md) | Music & acoustics | Silent Video | Silent guitar tablature across string changes and position shifts |
| [`music-guitar-tab-002`](tasks/music-guitar-tab-002/instruction.md) | Music & acoustics | Silent Video | Silent classical guitar tablature with independent bass and melody |
| [`music-pen-click-song-001`](tasks/music-pen-click-song-001/instruction.md) | Music & acoustics | Silent Video | Identify a tune from silent pen-button presses |
| [`music-penbeat-silent-001`](tasks/music-penbeat-silent-001/instruction.md) | Music & acoustics | Silent Video | Transcribe two-pen percussion from silent video |
| [`music-piano-silent-001`](tasks/music-piano-silent-001/instruction.md) | Music & acoustics | Silent Video | Silent acoustic piano visual-to-note transcription |
| [`music-piano-silent-002`](tasks/music-piano-silent-002/instruction.md) | Music & acoustics | Silent Video | Silent two-hand grand piano transcription from an oblique angle |
| [`music-piano-silent-003`](tasks/music-piano-silent-003/instruction.md) | Music & acoustics | Silent Video | Silent two-hand piano transcription across a change in accompaniment |
| [`music-polyphonic-av-001`](tasks/music-polyphonic-av-001/instruction.md) | Music & acoustics | Audio-Visual | Multi-instrument polyphonic audio-visual disentanglement and target-player chromatic pitch/rest binding across 10 string-quartet excerpts (48 kHz native mono mix, strict zero-face 2x2 grid) |
| [`music-ripple-song-001`](tasks/music-ripple-song-001/instruction.md) | Music & acoustics | Silent Video | Identify a song and its excerpt from silent water ripples |
| [`music-ripple-song-002`](tasks/music-ripple-song-002/instruction.md) | Music & acoustics | Silent Video | Identify a song and its excerpt from silent water ripples |
| [`phys-balloon-count-001`](tasks/phys-balloon-count-001/instruction.md) | Physical sciences | Audio-Visual | Count the objects |
| [`phys-balloon-count-002`](tasks/phys-balloon-count-002/instruction.md) | Physical sciences | Audio-Visual | Count the objects |
| [`phys-balloon-count-003`](tasks/phys-balloon-count-003/instruction.md) | Physical sciences | Audio-Visual | Account for the balls |
| [`phys-chladni-video-001`](tasks/phys-chladni-video-001/instruction.md) | Physical sciences | Silent Video | Ordering 8 Full-HD live vibrating copper-plate Chladni standing-wave video clips by strictly ascending resonant excitation frequency (534 Hz to 4828 Hz) |
| [`phys-fluid-flow-001`](tasks/phys-fluid-flow-001/instruction.md) | Physical sciences | Silent Video | Non-monotonic heater wall-temperature inversion across 6 textbook pool-boiling phase-transition regimes (nucleate -> CHF -> transition -> Leidenfrost film boiling) |
| [`phys-focus-distance-001`](tasks/phys-focus-distance-001/instruction.md) | Physical sciences | Silent Video | Estimate three horizontal distances |
| [`phys-hidden-prop-av-001`](tasks/phys-hidden-prop-av-001/instruction.md) | Physical sciences | Audio-Visual | Joint audio-visual hidden liquid fill-fraction inversion across 7 mid-pour clips into 3 opaque vessels of differing heights and cavity geometries (48 kHz native acoustics) |
| [`phys-honeycomb-pressure-001`](tasks/phys-honeycomb-pressure-001/instruction.md) | Physical sciences | Multi-Image | Recover paired pressure measurements from a buckled elastomeric honeycomb |
| [`phys-photoelastic-stress-001`](tasks/phys-photoelastic-stress-001/instruction.md) | Physical sciences | Silent Video | Ordering 8 shuffled crossed-polarizer photoelastic macro samples of a V-notched beam by strictly ascending applied bending load |
| [`phys-pour-volume-001`](tasks/phys-pour-volume-001/instruction.md) | Physical sciences | Silent Video | Silent visual liquid flow-rate integration and hidden poured water mass estimation |
| [`phys-pour-volume-002`](tasks/phys-pour-volume-002/instruction.md) | Physical sciences | Silent Video | Estimate the volume of water poured into a cup from a silent video |
| [`phys-windtunnel-wake-001`](tasks/phys-windtunnel-wake-001/instruction.md) | Physical sciences | Silent Video | Inverting hidden upstream airfoil aerodynamic configuration and stall state from occluded wind-tunnel downstream smoke wakes |
| [`sport-badminton-tension-001`](tasks/sport-badminton-tension-001/instruction.md) | Sports | Audio-Visual | Ordering 7 live indoor badminton smash audiovisual clips by strictly ascending racket string tension (11 lbs to 31 lbs) |
| [`sport-cueball-leave-001`](tasks/sport-cueball-leave-001/instruction.md) | Sports | Silent Video | High-speed continuous cue-ball spin positioning and final resting (x, y) prediction from mid-approach truncated pro snooker shots |
| [`sport-snooker-multicushion-001`](tasks/sport-snooker-multicushion-001/instruction.md) | Sports | Silent Video | Early-truncated real-match snooker shot outcome prediction (6 pockets + miss) |
| [`sport-tennis-serve-001`](tasks/sport-tennis-serve-001/instruction.md) | Sports | Audio-Visual | Early-truncated Full-HD (1920x980) real indoor tennis serve video + 48kHz native court audio predicting Hawk-Eye far-court bounce coordinates before ball landing |
| [`trans-f1-speed-001`](tasks/trans-f1-speed-001/instruction.md) | Transport & aerospace | Silent Video | First-person race car visual odometry instantaneous speed estimation |
| [`trans-fpv-heading-001`](tasks/trans-fpv-heading-001/instruction.md) | Transport & aerospace | Silent Video | First-person fixed-wing FPV 3D visual odometry cumulative heading integration |
| [`trans-rail-speed-001`](tasks/trans-rail-speed-001/instruction.md) | Transport & aerospace | Silent Video | Estimate five trackside radar speed readings from passing trains with known gauge and two reference passes |
| [`trans-rally-speed-001`](tasks/trans-rally-speed-001/instruction.md) | Transport & aerospace | Silent Video | Monocular instantaneous vehicle speed on two unpaved rally stages |
| [`trans-rally-speed-002`](tasks/trans-rally-speed-002/instruction.md) | Transport & aerospace | Silent Video | Monocular instantaneous vehicle speed on a continuous mountain rally stage |
| [`trans-rover-slip-001`](tasks/trans-rover-slip-001/instruction.md) | Transport & aerospace | Silent Video | Match rover wheel motion to instrumented slip records |
| [`trans-uav-gravity-accel-001`](tasks/trans-uav-gravity-accel-001/instruction.md) | Transport & aerospace | Silent Video | Monocular uncalibrated UAV gravity-anchored 3D metric horizontal acceleration inversion across 10 indoor flight clips (EuRoC MAV Vicon + IMU ground truth) |

</details>

## Data Provenance & License Notice

- **Code & Benchmark Harness:** Evaluation scripts, task manifests, and documentation are released under the [MIT License](LICENSE).
- **Research Use Only:** This benchmark (`v0.1`) is provided strictly for non-commercial academic research and model evaluation. Commercial redistribution or training-set ingestion is prohibited.
- **Media Provenance & Copyright:** Each task's `task.toml` records its `source_platform`, `source_id`, and `source_license`. Original captures and synthetic optics tasks use `CC-BY-4.0`; open academic dataset derivatives (Zenodo, HuggingFace, ETH3D, TUM RGB-D, NIST, etc.) remain governed by their original licenses; public video clips (YouTube, Bilibili) remain the copyright of their respective creators and are referenced solely for academic evaluation. Rights holders may [open an issue](https://github.com/vision-last-exam/vision-last-exam/issues/new) for prompt review and takedown. 

## Citation

If you use Vision's Last Exam (VLE) in your research, please cite:

```bibtex
@misc{vle2026,
  title        = {Vision's Last Exam (VLE): A Native Multimodal Benchmark for Superhuman Visual Intelligence},
  author       = {Vision's Last Exam (VLE) Contributors},
  year         = {2026},
  version      = {v0.1.0},
  howpublished = {\url{https://github.com/vision-last-exam/vision-last-exam}}
}
```

## Contributing

**Vision's Last Exam** welcomes community contributions of new tasks (`[Task]`), fixes to existing tasks (`[Fix]`), domain reviews, and evaluation tooling.

### Paper Co-Authorship & Public Attribution

- **Paper authorship cutoff:** High-quality contributions submitted before **January 10, 2027, 12:00 PM (UTC+8)** that pass review, merge into `main`, and ship in the official release count toward paper co-authorship (placeholder drafts do not qualify).
- **Co-author eligibility (via any track):**
  - **New tasks:** Reach **`>= 3.0` points (at least 3 diverse, independent tasks)** — `1.0` pt per independent task, `0.25` pt per same-source variant capped globally at `1.5` pts per source, split equally for co-authored tasks.
  - **Domain experts & track contributors:** If you bring deep domain expertise or would like to systematically contribute to a specific domain, track, review effort, or core evaluation infrastructure, please reach out via [Issues](https://github.com/vision-last-exam/vision-last-exam/issues/new/choose) or our community channels below to discuss collaboration and authorship.
- **Post-cutoff contributions:** Valid contributions submitted after **January 10, 2027, 12:00 PM (UTC+8)** remain welcome and are credited on **GitHub (README `Open-Source Contributors`, Release Notes, `CITATION.cff`) and the public blog**, without inclusion in paper authorship.
- **Quality curation:** Points and paper co-authorship apply to high-quality tasks directly authored by the contributor, merged into `main` through `2 / 2` review, and included in the final official release.

### How to Participate & Full Guides

- **New Tasks (`[Task]`):** Submit `1 PR = 1 Task` (against `main` by default) meeting the 4 design criteria (positioning & originality, beyond human limits with frontier model self-eval, closed `Solvability Reason`, anti-cheat & verifier rigor); approved `2 / 2` tasks (both `Strong Accept` and `v0.2-borderline`-tagged candidates) auto-retarget and merge into the active `v0.2` pre-release staging branch for scheduled full-model evaluation and final `v0.2.0` release curation into `main` (see [docs/CONTRIBUTING.md §4](docs/CONTRIBUTING.md#4-public-attribution--co-authorship)).
- **Existing Task Fixes (`[Fix]`):** Batch same-class mechanical fixes into one PR without altering frozen `v0.1` media or ground truth (`main` stays frozen at `v0.1.1`; approved fixes auto-retarget and merge into `v0.2`). Open an [Issue](https://github.com/vision-last-exam/vision-last-exam/issues/new/choose) for `v0.2` solvability or calibration proposals.
- **Full documentation:** [Submission, Engineering & Attribution Guide](docs/CONTRIBUTING.md) ([中文](docs/CONTRIBUTING_zh.md)) · [Task Design & Acceptance Criteria](docs/TASK_DESIGN.md) ([中文](docs/TASK_DESIGN_zh.md)) · [Coding Agent Rules](AGENTS.md)

## Authors & Contributors

| Role | Members |
| :--- | :--- |
| **Project Leads** | [Tongxu Luo](https://github.com/tongxuluo), [Jiaxi Bi](https://github.com/bijiaxihh), [Rongsheng Wang](https://github.com/WangRongsheng), [Ke Ji](https://github.com/1KE-JI), [Fan Bu](https://github.com/ciwei6107563), [Yihang Du](https://github.com/YihDu) |
| **Core Contributors** *(Alphabetized)* | Zhe Cao, Yuxin Chen, Jingyuan Hu, Zilong Huang, Tianjie Ju, Ziran Li, Aiden Lin, Siqi Rao, Jiaming Wang, Minghao Wu, Longtai Xie, Fei Xiong, Chenming Xu, Ziang Ye, Ruijie Zhang, Zijing Zhang, Guo Zhu, Qiming Zhu, Wenting Zou |
| **Open-Source Contributors** *(auto-updated)* | <!-- OPEN_SOURCE_CONTRIBUTORS:START -->[@2018cx](https://github.com/2018cx), [@Alita-xky](https://github.com/Alita-xky), [@Bobyue0118](https://github.com/Bobyue0118), [@cdb342](https://github.com/cdb342), [@chenxz1111](https://github.com/chenxz1111), [@DjangoJungle](https://github.com/DjangoJungle), [@Gdw040199](https://github.com/Gdw040199), [@Hoyant-Su](https://github.com/Hoyant-Su), [@Jerry391](https://github.com/Jerry391), [@junhua-l](https://github.com/junhua-l), [@jweihe](https://github.com/jweihe), [@TinyTigerPan](https://github.com/TinyTigerPan), [@VoyageWang](https://github.com/VoyageWang), [@yhzhu99](https://github.com/yhzhu99), [@YinBo0927](https://github.com/YinBo0927), [@yisuanwang](https://github.com/yisuanwang)<!-- OPEN_SOURCE_CONTRIBUTORS:END --> |
| **Corresponding Authors** | Xierui Song, David Tang, Benyou Wang |

## Community

Welcome to the **Vision's Last Exam** open-source community! Find us here 👇

- **Official website:** https://vision-last-exam.github.io/
- **Leaderboard:** https://vision-last-exam.github.io/leaderboard/
- **GitHub:** https://github.com/vision-last-exam/vision-last-exam
- **Hugging Face Assets:** https://huggingface.co/datasets/vision-last-exam/vle-assets
- **X (Twitter):** https://x.com/kuro_xiro/status/2135800386695176261
- **Xiaohongshu (RED):** https://xhslink.com/o/AOYCCyjJz03
- **Paper:** Coming soon

Join our WeChat developer group (Chinese):

<p align="center">
  <img src="media/community/vle-weixin-group.jpg" width="300" alt="Vision's Last Exam developer WeChat group QR code">
</p>

> The QR code expires periodically and is refreshed in this README — this one is valid through Dec 31. If it has expired, please open an issue and we will update it.

Everyone is welcome to discuss anything about large models, share industry insights, and exchange open-source projects. 🈲 **No advertising, recruiting, or promotion** — for community collaborations, events, or other promotional content, please DM the group owner or an admin for approval first.

👏 We keep tasks **open for long-term community contribution** — see [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) for submission guidelines and authorship details.
