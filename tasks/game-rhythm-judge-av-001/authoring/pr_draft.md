## Summary

Judge 10 real arcade *Taiko no Tatsujin* 2.00 s handcam clips (`all_good` vs. `has_ok`) from drum-and-sticks-only video (`504x424` @ `30 fps`) and synchronized `48 kHz` microphone audio with the arcade screen completely cropped out — testing whether frontier multimodal agents can act as the arcade's ±25 ms timing judge by fusing stick-strike localization (Don face vs. Ka rim) with millisecond-precision BGM-to-impact timing analysis.

- **Type:** [x] New Task (`1 PR = 1 Task`)  /  [ ] Task Fix (`task-fix`, batched by defect class)  /  [ ] Infra / Docs
- **Task ID(s):** `game-rhythm-judge-av-001`
- **Domain / Capability & Novelty (New Tasks):** `D08 Games & Magic / I. Micro-Perception / audio_visual (strict_zero_face)` — Targets a triple blue-ocean slot (`D08` sparse with zero `I. Micro-Perception` strong-accepts; `audio_visual` `0/22` new `v0.2` merges; zero rhythm-game timing adjudication tasks across all merged tasks and open PRs). Unlike general action recognition, arcade *Taiko* `良` (`±25 ms`) vs. `可` (`±25..75 ms`) judgment requires isolating real wooden *bachi*-on-drum transients from mixed arcade BGM and measuring sub-frame drift relative to the underlying musical beat grid.
- **HF Asset PR (only if media > 30 MiB via `scripts/stage_large_assets.py`):** `N/A` (`2.00 MiB` total in Git).

### Solvability, Ground Truth Provenance & Frontier Self-Evaluation (New Tasks — skip for Fix / Infra PRs)

- **Solvability Reason:** Each `2.00 s` clip (`504x424` @ `30 fps`, `48 kHz` mono AAC) captures the same single-player Oni full-combo run on the same stationary cabinet with the arcade screen removed (`authoring/clip_preview.jpg`). While `30 fps` video shows stick swings and distinguishes center-face (*Don*) vs. rim (*Ka*) hits, the `48 kHz` audio track provides `0.02 ms` temporal resolution to detect impact transients against the rhythmic BGM subdivision grid and spot off-beat hits slipping outside the `±25 ms` `良` window into `±25..75 ms` (`可`). All coarse shortcuts fail (`file_size`: 30–50%, `top_border_screen_reflection`: 30–50%, `visual_motion_energy`: 20–60%, `audio_only_coarse_stats`: 40–50%; uniform random guess `1 / 2^10 = 0.098%`, balanced `1 / C(10,5) = 0.397%`).
- **Ground Truth Provenance:** Single unedited 1080p @ `30 fps` arcade handcam recording (`BV16X4BeKEji`, *Unwelcome School (MRM REMIX) 26可 全连 手元*, `Bilibili-Academic-Research`). Ground truth comes directly from the arcade cabinet's hardware judgment readout (`良` gold kanji vs. `可` white kanji) captured simultaneously in the cropped-out right half of the frame; verified exhaustively in `tasks/game-rhythm-judge-av-001/authoring/gt_proof.jpg` (5 `all_good` windows verified across 60 frames with zero `可`, 5 `has_ok` windows verified with bold template-matched `可` flashes at randomized internal offsets `+0.57..+1.43 s`).
- **Frontier Model Self-Evaluation:** *Draft PR — pending human review:* will run `>= 1` mainstream frontier model in an airgapped agent harness with code execution enabled (`web_search = 0`) and paste per-clip `X/10` accuracy breakdown and failure analysis here before marking Ready for review.

## Checklist

- [ ] *(Task PRs)* `python3 scripts/validate_tasks.py tasks/game-rhythm-judge-av-001` passes with `0 errors`.
- [ ] *(Task PRs)* `harbor run -p tasks/game-rhythm-judge-av-001 --agent oracle` (`= 1.0`) and `--agent nop` (`= 0.0`) pass.
- [ ] *(Task PRs)* All tolerances, units, and schema rules in `tests/evaluate.py` are stated in `instruction.md` (no leaked GT values in examples), and invalid JSON exits `0` with `reward = 0`.
- [ ] *(Task PRs)* Media is uncompressed, `<= 30 MiB` total in Git (or staged via `scripts/stage_large_assets.py`), stripped of URLs/IDs/GPS/EXIF, and has `0` audio streams if `silent_video` / `audio_removed = true`.
- [ ] *(New Tasks)* Meets [docs/TASK_DESIGN.md](https://github.com/vision-last-exam/vision-last-exam/blob/main/docs/TASK_DESIGN.md) (originality / no pure reskins, random-guess chance `< 5%`, `Solvability Reason`, self-evaluation on `>= 1` mainstream frontier model, no vendor-written work or undisclosed COI).
- [ ] **"Allow edits by maintainers"** is checked on this PR (on personal forks where available).
- [ ] **AI usage disclosure** (tools/models used and what the human verified): Antigravity agent assisted with sourcing, template-matched arcade judgment scanning, drum-only cropping/sanitization, anti-shortcut auditing, Harbor 1.4 scaffolding, and robustness checks; human review of media, ground truth, `instruction.md`, and frontier self-eval pending before marking Ready.
