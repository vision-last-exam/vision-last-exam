# Airgapped Flagship Blind Evaluation (`bio-waggle-runs-001`)

Both flagship models were evaluated blind under strictly airgapped offline execution (`web_search = 0`, network denied via OS sandbox, workspace containing only `comb.mp4`, with no access to `tests/`, `solution/`, or `authoring/`). Each model had multi-turn tool access to Python 3.11 (`numpy`, `scipy`, `cv2`, `PIL`) and an image-inspection tool (`view_image`) to examine extracted frames, crops, and diagnostic plots. Both produced complete, schema-valid `/workspace/answer.json` files and were graded by the unmodified `tests/test.sh` and `tests/evaluate.py`.

## Summary

| Model | Effort | Turns | Wall time | Total tokens | Submitted / Ref | Count-exact clips | Joint matched | Event F1 | Binary Reward |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `gpt-6.3-astra` | `xhigh` | 32 | 548.3 s | 1,061,736 | 20 / 19 | 6 / 7 | 18 / 19 | 0.923 | **0** |
| `claude-opus-5-6` | `xhigh` | 11 | 412.9 s | 327,440 | 19 / 19 | 7 / 7 | 18 / 19 | 0.947 | **0** |

## Failure Attribution

Both runs understood the prompt, coordinate convention, and JSON schema (`valid: true`, `19/19` onset and offset matches on both models). Failures stem from fine-grained visual discrimination and spatio-temporal binding on the crowded comb:

1. **`gpt-6.3-astra` (`xhigh`, `reward = 0`):**
   - **Clip A (heading error on short run):** Predicted `[236, 342, 705, 491, 84]` against reference `[236, 358, 698, 491, 105]` — onset/offset/midpoint were all within tolerance (`df = (+0, -16)`, `dist = 7.0 px`), but the directed heading was off by **21 deg** (allowance: 18 deg), yielding `3/4` joint in Clip A despite `4/4` separate timing-and-localization and `4/4` separate heading matches.
   - **Clip G (extra false positive):** Submitted 3 runs instead of 2. The extra detection `[88, 337, 576, 524, 89]` sits 57.6 px away from the nearest true active run (`[210, 483, 584, 581, 117]`). Checking frames 270–330 of Clip G directly in `comb.mp4`, the 10–17.5 Hz temporal power fraction at `(576, 524)` is only `0.211` (reversal score `27.7`), versus `0.467` (`90.2`) and `0.556` (`93.5`) at the two genuine active dancers; a bee near `(588, 523)` does not begin waggling until local frame 488 (188 frames after the query).

2. **`claude-opus-5-6` (`xhigh`, `reward = 0`):**
   - Matched all 7/7 clip counts, 19/19 timings, and 19/19 headings, passing Clips A, B, C, E, F, and G completely (`16/16`), but missed one run in **Clip D**: predicted `[31, 345, 612, 519, 76]` against reference `[24, 346, 630, 520, 62]`, giving an 18.03 px Euclidean midpoint error (`dx = -18 px, dy = -1 px`, allowance: `18.0 px`, alongside a 14 deg heading shift) from tracking the oscillating abdomen tip rather than the advancing body center on a 322-frame run.
