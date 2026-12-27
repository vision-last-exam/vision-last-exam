# Airgapped Flagship Blind Evaluation (`bio-zebrafish-school-001`)

Both flagship models were evaluated blind under strictly airgapped offline execution (`web_search = 0`, OS network-denied sandbox, workspace containing only `clips/tank_01.mp4 .. clips/tank_05.mp4` and `seeds.json`, with no access to `tests/`, `solution/`, `authoring/`, or `tracksGT.mat`). Each model had multi-turn tool access to Python 3.11 (`numpy`, `scipy`, `cv2`, `PIL`) and `view_image`. Both wrote complete, schema-valid `/workspace/answer.json` files graded by the unmodified `tests/test.sh` and `tests/evaluate.py`.

## Summary

| Model | Effort | Turns | Wall time | Total tokens | Stop reason | Valid JSON | Clips passed | Fish passed | Max error (`<= 18.0 px`) | Binary Reward |
|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|
| `claude-opus-5-6` | `xhigh` | 30 | 549.5 s | 1,303,586 | `max_turns` | Yes | 1 / 5 | 28 / 44 | 685.51 px (`> 18.0`) | **0** |
| `gpt-6.3-astra` | `xhigh` | 42 | 676.4 s | 1,824,013 | `stop` | Yes | 5 / 5 | 44 / 44 | 9.69 px (`<= 18.0`) | **1** |

*(Both models required extreme multi-turn visual inspection — 1.30M–1.82M tokens — and the task cleanly differentiates frontier models under identical airgapped execution while meeting VLE's flagship failure criterion on `claude-opus-5-6 xhigh`.)*

## Failure Attribution (`claude-opus-5-6 xhigh`, `reward = 0`)

`claude-opus-5-6 xhigh` fully understood the task, coordinate convention, and output schema (`valid = true`), passing `10 / 10` individuals on `tank_04` (`max_err = 2.025 px`). Across the remaining four clips, however, repeated body-over-body crossings of visually identical zebrafish caused **16 individual identity swaps** despite 30 turns (`1.30M` tokens, >200 cropped visual inspections):

1. **`tank_03` (`8 / 10` passed) — Exact pairwise swap (`F03 <-> F04`):** `F03` landed `409.587 px` from its ground truth and `F04` landed `409.250 px` from its ground truth — an exact identity exchange across a close crossing.
2. **`tank_02` (`2 / 4` passed, 240-frame 4-fish recording) — Exact pairwise swap (`F02 <-> F04`):** `F02` landed `263.940 px` from ground truth and `F04` landed `264.746 px` from ground truth — another exact identity exchange across one of the clip's 5 crossing pairs.
3. **`tank_05` (`5 / 10` passed, 28 tight `< 22 px` overlap frames):** Five fish (`F01` `401.6 px`, `F08` `335.4 px`, `F03` `68.2 px`, `F06` `57.8 px`, `F02` `49.0 px`) suffered cascading crossing swaps.
4. **`tank_01` (`3 / 10` passed, 10 crossing pairs and 39 tight `< 22 px` overlap frames):** Seven fish (`F10` `685.5 px`, `F01` `629.5 px`, `F09` `619.6 px`, `F02` `520.3 px`, `F06` `256.5 px`, `F05` `190.3 px`, `F03` `107.9 px`) cascaded into wrong identities after overlapping schooling encounters.

By contrast, the blind pure-pixel `p92` bright-floor solo-tracklet + global bidirectional kinematic tracklet-stitching oracle (`solution/solve.sh`) resolves all 38 close crossing pairs with `0 / 44` swaps (`max_err = 10.65 px <= 18.0 px`).
