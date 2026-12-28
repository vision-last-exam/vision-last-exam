# Frontier Model Self-Evaluation — `trans-swir-drones-001`

- **Frozen blind bundle:** `field/blind/trans-swir-drones-001.zip` (`23.52 MiB`, SHA-256 `3e6fabb599cfe76422c83ee7ea6e769017902350579610f9d863b4a27cf85b54`, containing only `instruction.md` and `workspace/clip_01.mp4 .. clip_12.mp4`).
- **Evaluation harness:** Airgapped macOS sandbox (`web_search = 0`, zero network, zero access to `tests/`, `solution/`, or `authoring/`), tools `run_python` (NumPy/SciPy/OpenCV/PIL) + `view_image`, budget `--max-turns 25 --max-wall 900`.

## Results Summary

| Model | Effort | Airgapped (`web_search`) | Turns | Wall (s) | Tools (`py` / `img`) | Stop Reason | Clips Passed | TP / GT | Worst Err (px) | Reward |
|---|---|---|---:|---:|---|---|---:|---:|---:|---:|
| `gpt-6.3-astra` | `xhigh` | Yes (`0`) | 22 | 296.4 | `9 / 43` | `stop` | `11 / 12` | `26 / 27` | `9.33` (matched) | **`0`** |
| `claude-opus-5-6` | `xhigh` | Yes (`0`) | 13 | 257.8 | `10 / 82` | `stop` | `12 / 12` | `27 / 27` | `11.15` | **`1`** |

## Failure Analysis (`gpt-6.3-astra xhigh`, `reward = 0`)
- `gpt-6.3-astra xhigh` terminated cleanly (`stop_reason = "stop"`, `549,043` tokens, `22` turns, `9` Python scripts, `43` visual image inspections) and emitted a schema-valid `answer.json` with exact drone counts across all 12 clips (`27` submitted tracks, correctly returning `[]` on both zero-drone negatives `clip_02` and `clip_08`).
- It failed genuinely on **`clip_04`** (two dark quadcopters flying fast in front of a 95% wind-swayed bright SWIR tree canopy): unnormalized temporal background subtraction (`med - f[0]`) plus wide morphological dilation fused dark swaying foliage shadows at `(245, 600)` and `(278, 625)` into the lower quadcopter's left rotor silhouette, shifting its reported `start` center to `(304, 612)` — **`26.0 px`** from ground truth `(329.65, 607.84)` (exceeding the `20.0 px` gate; `tp = 1/2`).
- By contrast, the blind non-ML SWIR physics oracle (`solution/solve.py`) uses homomorphic illumination normalization over dense canopies and locates both `clip_04` drones within `8.37 px` (`12/12` clips, `27/27` drones, worst error `8.95 px`).

## Passing Run Note (`claude-opus-5-6 xhigh`, `reward = 1`)
- `claude-opus-5-6 xhigh` solved all 12 clips (`reward = 1`, `worst_anchor_err_px = 11.15` on `clip_11`) in `13` turns (`514,095` tokens, `257.8 s`), relying heavily on manual visual verification (`82` `view_image` calls across sampled contact sheets and cropped anchor checks) combined with `10` Python scripts.
- Even with 82 visual inspections, its worst error (`11.15 px`) exceeded the blind non-ML oracle (`8.95 px`), and all 4 default classical CV pipelines score `0/12`.
