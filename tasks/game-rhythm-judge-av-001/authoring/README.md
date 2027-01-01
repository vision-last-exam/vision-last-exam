# `game-rhythm-judge-av-001` — Authoring & Verification Notes

## Overview

Judge **10 arcade Taiko no Tatsujin 2.00 s handcam clips** (`clip_01.mp4`..`clip_10.mp4`) as **`all_good`** (every hit `良`, within `±25 ms`) or **`has_ok`** (at least one hit `可`, `±25..75 ms`), with the arcade screen **completely cropped out**.

- **Domain / Capability / Modality:** `D08 Games & Magic` · `I. Micro-Perception` · `audio_visual` (`face_policy = "strict_zero_face"`)
- **Class balance:** `5 all_good` / `5 has_ok` (shuffled with seed `20261230`)
- **Random-guess probability:** `1 / 2^10 = 0.098%` (`1 / C(10,5) = 0.397%` knowing the 5/5 balance; both `<< 5%`)
- **Total asset size:** `2.00 MiB` (`<= 30 MiB`, committed directly in Git)

## Source Provenance

- **Platform / ID:** Bilibili `BV16X4BeKEji` (`【国行太鼓达人】表银行不妙曲 Unwelcome School (MRM REMIX) 26可 全连 手元`, `Bilibili-Academic-Research`)
- **Native stream:** `1920x1080` @ `30 fps`, `48 kHz` stereo AAC (`231 kb/s`), stationary tripod single-player Oni full-combo run.
- **De-identification & crop:** Strict `crop=760:640:0:440` scaled to `504x424` @ `30 fps` (`60` frames exact `2.00 s`, `48 kHz` mono CBR `128k` AAC, `-map_metadata -1 -fflags +bitexact`). Excludes 100% of the arcade screen, player face, mirror, watermark, and cabinet signage (`authoring/clip_preview.jpg`).
- **Hardware ground truth:** Verified directly against the cropped-out arcade screen's official `良` (gold kanji + sunburst) vs. `可` (white kanji + silver ring) judgment readout (`authoring/gt_proof.jpg`). Every `all_good` clip was checked across the full 2.00 s window (template `max_s_ok < 0.42` + 30-thumbnail strip verification); every `has_ok` clip contains a clear, bold template-verified `可` flash at a randomized internal offset (`+0.57 s` to `+1.43 s`).

## Anti-Shortcut Audit (`authoring/shortcut_audit.py`)

- `Majority class`: **`5/10` (`50%`)**, `reward = 0`
- `file_size_only`: LOO centroid **`3/10` (`30%`)**, 1-NN **`5/10` (`50%`)**, `reward = 0`
- `top_border_screen_reflection`: LOO centroid **`5/10` (`50%`)**, 1-NN **`3/10` (`30%`)**, `reward = 0`
- `visual_motion_energy_only`: LOO centroid **`6/10` (`60%`)**, 1-NN **`2/10` (`20%`)**, `reward = 0`
- `audio_only_coarse_stats`: LOO centroid **`5/10` (`50%`)**, 1-NN **`4/10` (`40%`)**, `reward = 0`
