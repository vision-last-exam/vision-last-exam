# Blind Evaluation & Provenance Log — `forensics-scientific-copymove-001`

## 1. Local Static, Verifier, Oracle & Shortcut Checks

- `scripts/validate_tasks.py tasks/forensics-scientific-copymove-001`: **PASSED** (`0` errors, `0` warnings).
- `scripts/check_verifier_robustness.py --strict-duplicate-keys --strict-nan`: **PASSED** (`10/10` probes including `empty_file`, `malformed_json`, `null_root`, `wrong_root_type`, `nan`/`inf`/`-inf`, top-level & nested duplicate keys, and `huge_integer` overflow — all exit `0`, `reward = 0`).
- `scripts/audit_prompt_examples.py`: **PASSED** (`0` matching examples, `0` periodic series).
- Blind text-only shortcut probes (`all_false`, `alternating`): **`reward = 0`** (`0/15` localized).
- `Nop`: `reward = 0`; Deterministic non-ML `Oracle` (`solution/solve.sh`): `reward = 1` (`15/15` TP, `15/15` TN, `15/15` localized, `max_err = 8.12 px`).

## 2. Ground Truth Provenance & Integrity Audit

- **Authoritative source:** Training split of the **Recod.ai/LUC Scientific Image Forgery Detection** Kaggle competition (organized by Recod.AI, Institute of Computing, University of Campinas with LUC collaborators, released under **`CC-BY-SA-4.0`**), accessed via the pinned HuggingFace mirror [`Emulated-Inc/copymove`](https://huggingface.co/datasets/Emulated-Inc/copymove/tree/8a247675d5b11ac4547971850c65a1632fb134ee) (`data/train.csv` and `data.manifest.tsv`).
- **Deterministic label-derivation audit:** All 30 source image files and `data/train.csv` were SHA-256 verified against `data.manifest.tsv`. Each published 1-based column-major RLE mask was independently decoded via a separate cumulative-sum implementation, and 8-connected components (`>= 120 px`) were recomputed. All 30 re-encoded 8-bit PNG rasters match their decoded inputs pixel-for-pixel, and all 30 labels plus all 30 component centroids, bounding boxes, and areas match `tests/gt.json` exactly. The 31st file under `environment/assets/` is `manifest.json` (listing filenames and pixel dimensions of `fig_01.png`..`fig_30.png`).
- **Scope note:** Recod.ai/LUC released the competition figures and binary copy-move RLE masks under `CC-BY-SA-4.0` without separate pre-edit originals or edit logs. Accordingly, `instruction.md`, `task.toml`, and `NOTICE` drop the earlier unsupported "official human" wording and explicitly define `forged` as the dataset's copy-move label (making no claim about publication or author conduct). All 30 figures were visually verified (`0` faces, `0` URLs/watermarks/answer reveals).

## 3. Airgapped Multi-Turn Frontier Blind Evaluation (`web_search = 0`)

| Model (Effort) | Prompt Revision | Airgapped | Reward | Stop Reason | Turns | Wall Time | Tokens | Outcome |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `claude-opus-5-6` (`xhigh`) | Original (`0e6f305`, identical 30 figures & GT) | Yes (`web_search=0`) | **0** | `stop` | `9` | `394.11 s` | `270K` | `15/15` TP, `14/15` TN — **1 false positive on `fig_11`** (authentic TEM dendritic nanostars, visually verified to have 5 distinct branching crystal morphologies with zero pixel cloning). |
| `claude-opus-5-5` (`xhigh`) | Revised (`instruction.md`, identical 30 figures & GT) | Yes (`web_search=0`) | **1** | `stop` | `22` | `319.82 s` | `410,165` | `30/30` classified, `15/15` localized (`max_err = 33.80 px` vs `35.0 px` limit). |
| `gpt-6.3-astra` (`xhigh`) | Original (`0e6f305`, identical 30 figures & GT) | Yes (`web_search=0`) | **1** | `stop` | `37` | `694.45 s` | `1.14M` | `30/30` classified, `15/15` localized (`max_err = 8.09 px`), requiring 37 turns and >1.1M tokens of patch correlation & visual verification. |

*(Prior 900 s timeout runs of `gemini-4-neon` and `mimo` are excluded and not counted as visual failures.)*
