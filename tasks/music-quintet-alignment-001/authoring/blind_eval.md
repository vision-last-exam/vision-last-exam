# Blind Evaluation, Provenance & Review Audit — `music-quintet-alignment-001`

## 1. Local Static, Verifier, Oracle & Shortcut Checks

- `scripts/validate_tasks.py tasks/music-quintet-alignment-001`: **PASSED** (`0` errors, `0` warnings).
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan`: **PASSED** (`10/10` probes including `empty_file`, `malformed_json`, `null_root`, `wrong_root_type`, `nan`/`inf`/`-inf`, duplicate top-level & nested keys, and `unpaired_surrogate` — all exit `0`, `reward = 0`).
- Non-visual / shortcut baselines (all `reward = 0`):
  - Blind text-only identity order (`score_01 -> clip_01`..`score_30 -> clip_30`): **`3 / 30`** (`reward = 0`).
  - Bar-count / duration-only matching: **`7 / 30`** (`reward = 0`).
  - Independent row-wise Top-1 oracle scoring (without global 30×30 bijection): **`17 / 30`** (`56.7%`, `reward = 0`).
- `Nop`: `reward = 0`; Non-ML `Oracle` (`solution/solve.sh`): `reward = 1` (`30/30` exact bijection).

## 2. Independent Sample Selection & URMP Compositing Audit

- **Upstream source:** University of Rochester Multi-Modal Music Performance dataset (**URMP**, Li et al., *IEEE Trans. Multimedia* 2019, `doi:10.5061/dryad.ng3r749`, `CC0-1.0`), Mozart String Quintet K.515 (`44_K515_vn_vn_va_va_vc`), accessed via `omkar334/URMP-I2VA-Retrieval` (`segments/test-00000-of-00001.parquet`).
- **Exhaustive selection independent of reference-solver error:** The K.515 test split contains `41` segment rows (`systems 1..41`). Nine rows (`systems 14, 23, 24, 34–39`) are exact musical-repeat duplicates sharing identical `query_id` score images with earlier systems (`score-44-08`, `18`, `19`, `26–31`), which cannot form a 1-to-1 bijection unless deduplicated (`32` unique score systems). Of those `32`, only two structurally anomalous systems were excluded prior to solver evaluation: `system 1` (`score-44-01`, opening `3/4` time signature and sparse 2-violin pickup intro) and `system 15` (`score-44-15`, the unique mid-system `2/4 -> 1/4 -> 3/4` repeat-split meter engraving artifact). All remaining `30` unique score systems (`systems 2–13, 16–22, 25–33, 40–41`) were kept exhaustively with **zero reverse-filtering by reference-solver error**.
- **URMP composite ensemble clarification:** Per URMP's recording protocol, the 5 musicians were recorded individually against a common synchronization track and spatially composited side-by-side onto a uniform wood-paneled backdrop into one continuous ensemble video (`Vid_44_K515_vn_vn_va_va_vc.mp4`) with mixed audio (`AuMix`). Visual inspection across clips confirms identical 5-performer layout, lighting, clothing, and framing across all 30 clips, introducing no clip-specific compositing cues. The visual bottleneck resides strictly in reading the 30 five-stave sheet-music score images (`scores/score_01.png`..`score_30.png`, 3 clefs) and resolving pitch/harmony transpositions across rhythmically identical passages (e.g. `score_06` vs `score_10` and `score_18` vs `score_26`).

## 3. Airgapped Multi-Turn Frontier Blind Evaluation (`web_search = 0`)

| Model (Effort) | Airgapped | Reward | Stop Reason | Turns | Wall Time | Tokens | Result Breakdown |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `gpt-6.3-astra` (`xhigh`) | Yes (`web_search=0`) | **0** | `stop` | `25` | — | — | **`26 / 30` (`valid = true`):** Completed full 30-way bijection with normal stop, swapping two pairs of rhythmically identical, harmonically transposed passages (`score_06`/`score_10` and `score_18`/`score_26`). |
| `claude-opus-5-5` (`xhigh`) | Yes (`web_search=0`) | **0** | `wall_timeout` | `21` | `908.7 s` | `518,088` | **`10 / 30` (`33.3%`, `valid = true`):** Submitted a valid 30-way bijection before hitting the local 900 s wall budget; reported transparently as a wall-timeout run rather than a normal-stop failure. |
