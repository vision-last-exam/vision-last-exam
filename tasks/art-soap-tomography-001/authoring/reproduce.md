# Reproducing `art-soap-tomography-001` (v4 — Hardened Raw Wire-Cut Reveals)

## Source

Single-creator studio overhead cold-process soap tutorials and raw wire-cut videos from `卜卜老师的手工皂教室` (`mid:1914564754`) on Bilibili. All 10 true reveals and all 8 decoys are unedited flat upright interior bar cross-sections (zero post-cut hand-painting, zero stamped text, zero collages, zero rulers/hands/seams/borders).

- **10 true clip+bar pairs** (random seed `2026123107`):
  - `clip_01 -> bar_R` (`BV1wmSpzVEsH`, 奶油刮板): `26.0–84.0 s` pour -> `117.0 s` crisp bar face `[88,390,182,484]`
  - `clip_02 -> bar_F` (`BV1LQUdzdEBw`, 载着夕阳追晚霞): `16.0–96.0 s` pour -> `114.0 s` raw wire-cut `[250,344,352,446]` `rot90(3)`
  - `clip_03 -> bar_B` (`BV1UDUmzWE43`, 雪地小屋): `32.0–87.5 s` + `92.0–119.0 s` pour (4.5 s corner PiP sticker removed, zero scale/LCD) -> `134.0 s` raw wire-cut `[222,434,326,538]` `rot90(1)`
  - `clip_04 -> bar_M` (`BV1d7m9zjEq7`, 金辉晚照雷峰塔): `18.0–113.0 s` pour -> `126.0 s` raw wire-cut `[242,302,344,404]` `rot90(1)`
  - `clip_05 -> bar_I` (`BV1u3kYzAEoJ`, 七姐妹白崖): `18.0–121.0 s` pour -> `131.0 s` crisp unedited bar face `[252,174,334,256]` (cliff interior only, zero painted stamp)
  - `clip_06 -> bar_A` (`BV15ACTziERV`, 春之花海): `16.0–165.0 s` pour -> `BV1VACTziEfS` `12.0 s` raw wire-cut `[264,376,358,470]` `rot90(3)`
  - `clip_07 -> bar_E` (`BV1LPk2zLE8y`, 紫色的沼泽): `20.0–233.0 s` pour -> `238.5 s` raw wire-cut `[246,260,356,370]` `rot90(1)`
  - `clip_08 -> bar_G` (`BV1rH1fzwELZ`, 跃入粉海): `18.0–121.0 s` pour -> `BV1qjUzzyEC7` `88.0 s` raw wire-cut `[214,366,308,460]` `rot90(3)`
  - `clip_09 -> bar_K` (`BV1uxUGz9EgQ`, 彩虹落在山那边): `20.0–81.0 s` pour -> `95.0 s` raw wire-cut `[216,396,324,504]` `rot90(1)`
  - `clip_10 -> bar_C` (`BV1XS2NzTEXD`, 梅里雪山): `14.0–153.0 s` pour -> `172.0 s` single bar interior `[132,176,228,272]`
- **8 hard same-creator decoys** (distinct flat upright loaf/column bar cross-sections):
  - `bar_D` (`BV1QeSPzuE3x`, 放射分层): `33.0 s` interior `[192,192,316,316]`
  - `bar_H` (`BV18sCVz1EL6`, 水彩渲染法): `26.0 s` single unstamped raw bar `[8,430,80,502]`
  - `bar_J` (`BV1ZjSezAEND`, 郁金香嵌入): `151.0 s` single upright raw embed bar `[156,368,256,468]`
  - `bar_L` (`BV19iy8zKEMF`, 彩虹渲染皂): `22.0 s` raw wire-cut `[216,228,314,326]` `rot90(1)`
  - `bar_N` (`BV1m21mzLEo1`, 月挂中天): `16.0 s` single bar interior `[136,380,232,476]`
  - `bar_O` (`BV1Hs16z7ERg`, 烟雨西湖): `27.0 s` raw wire-cut `[216,404,328,516]` `rot90(1)`
  - `bar_P` (`BV1YoCez5EV7`, 花瓣渲染法): `65.0 s` flat upright single bar `[124,320,260,456]`
  - `bar_Q` (`BV1rH1fzwEGE`, 渐变分层): `34.7 s` flat upright single bar `[162,180,280,298]`

## v4 Hardening Changes

- Replaced **`clip_03` + `bar_B.png`** (`BV1tDUmzWEQF` smooth washed-out gradient, `2,527 B`, kitchen-scale green LCD in video) with **`BV1UDUmzWE43` (`雪地小屋`)** — richly stratified pour (zero LCD, zero corner PiP sticker) + crisp raw wire-cut (`12,763 B`, `grad=15.3`).
- Replaced **`bar_I.png`** (`clip_05`, blurred frame, `5,148 B`) with sharp `131.0 s` unedited interior crop from `BV1u3kYzAEoJ` (`22,856 B`, `grad=25.3`).
- Replaced **`bar_H.png`** (2×2 collage decoy) with single unstamped raw wire-cut bar from `BV18sCVz1EL6` (`16,175 B`, `grad=12.4`, `lap=3.1`).
- Replaced decoy **`bar_J.png`** (`BV1UDUmzWE43`, promoted to `clip_03`) with `BV1ZjSezAEND` (`19,909 B`, `grad=16.8`).
- Re-cropped **`bar_A, bar_C, bar_D, bar_E, bar_F, bar_G, bar_K, bar_L, bar_M, bar_N, bar_O, bar_P, bar_Q, bar_R`** so all 18 bars are strictly flat, upright, seam-free, ruler-free, finger-free, border-free, and table-free interior faces.

## Preprocessing

- Videos (`clip_01.mp4`–`clip_10.mp4`): uniform crop `480x252` at `(x=0, y=224)` (removes top watermark, any top-left PiP, overhead captions, and bottom subtitles; `strict_zero_face`), uniform temporal compression to `24–26 s`, `10 fps`, silent CBR `450 kbps` `libx264` (`yuv420p`, `-an -map_metadata -1 -fflags +bitexact -movflags +faststart`), `start_time = 0.000000`.
- Candidate cross-sections (`bar_A.png`–`bar_R.png`): tight interior face crop (excluding ruler ticks, cut wires, seams, table edges, and hands), rotated upright (`z = H` at top edge), resized to `320x320` 8-bit grayscale (`L`), iteratively standardized to global `mean ≈ 128.0`, `std ≈ 44.0`, stripped of all PNG metadata chunks.

## Audit

Run `python authoring/shortcut_audit.py` to reproduce all metadata, pixel/border/corner, HSV color-mask, container `start_time`/duration, classical-CV, 1D kymograph vertical-profile (normal/flipped), layer-transition-count, and constant-answer audits.

## Frontier Self-Evaluation (v4)

- **Model / Harness:** `Gemini Helium (High)` in isolated blind worker (Antigravity harness, Python/OpenCV/NumPy/SciPy/PIL/ffmpeg code execution enabled, `web_search = 0`, zero board/repo access).
- **Blind bundle SHA-256:** `6617f882bcf0e7b9f92ed5fb5a5047f9f16980e817850d8679b85c6a27ade8ef` (`instruction.md` + 10 videos + 18 bars).
- **Result:** **`reward = 0` (`2/10` exact matches)** in ~13 min (17 Python scripts); full per-item log in `authoring/self_eval_v4.json`.
  - Correct: `clip_01 -> bar_R`, `clip_02 -> bar_F`.
  - Confused: `clip_03 -> bar_M` (`bar_B`), `clip_04 -> bar_A` (`bar_M`), `clip_05 -> bar_L` (`bar_I`), `clip_06 -> bar_K` (`bar_A`), `clip_07 -> bar_O` (`bar_E`), `clip_08 -> bar_E` (`bar_G`), `clip_09 -> bar_I` (`bar_K`), `clip_10 -> bar_B` (`bar_C`).
