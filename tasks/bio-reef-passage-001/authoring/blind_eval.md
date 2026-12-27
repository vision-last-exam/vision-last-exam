# Airgapped Flagship Blind Evaluation (`bio-reef-passage-001`)

Flagship evaluation was performed blind under strictly airgapped offline execution (`web_search = 0`, network denied via OS sandbox, workspace containing only `dive.mp4` and `census.json`, with no access to `tests/`, `solution/`, or `authoring/`). The model had multi-turn tool access to Python 3.11 (`numpy`, `scipy`, `cv2`, `PIL`) and an image-inspection tool (`view_image`). The submitted `/workspace/answer.json` was graded by the unmodified `tests/test.sh` and `tests/evaluate.py`.

## Summary

| Model | Effort | Turns | Wall time | Total tokens | Stop reason | Valid JSON | Identities & Gates | Crossing times (`<= 3 f`) | Visit durations (`<= 4 f`) | Max `|dt|` | Binary Reward |
|---|---|---:|---:|---:|---|---|---|---|---|---:|---:|
| `gpt-6.3-astra` | `xhigh` | 52 | 650.1 s | 1,305,931 | `stop` | Yes | 28 / 28 | 26 / 28 | 12 / 14 | 6 f | **0** |

*(A secondary blind run of `claude-opus-5-6` at `xhigh` spent 15 turns / 1,959.8 s / 477,054 tokens extracting frames and inspecting fish crops before hitting the 1,500 s wall timeout prior to writing `answer.json`, confirming high visual inspection load; only the completed, schema-valid `gpt-6.3-astra xhigh` submission is used for failure attribution below.)*

## Failure Attribution (`gpt-6.3-astra xhigh`, `reward = 0`)

The model understood the full prompt, coordinate system, 4-gate geometry, and output schema (`error: null`), correctly recovering all 28/28 fish identities, crossing directions, gate labels, and strict chronological ordering—including Fish `E`'s 22-frame out-and-back return visit. Failure stems from genuine fine-grained underwater silhouette localization at low contrast against turbid reef water:

1. **Fish `H`, Visit 1 `IN` across Gate `L` (`x = 440`):** Predicted frame `38` vs reference frame `44` (`frame_error = -6`, allowance `±3 f`). Direct visual inspection of `dive.mp4` frames `38–46` confirms that at frame `38` Fish `H` extends from `x ≈ 240` (low-contrast slender tail) to `x ≈ 520` (snout), placing its bounding-box center near `x ≈ 380` (`60 px` outside Gate `L`); the model locked onto the darker anterior trunk/head and truncated the faint tail. At reference frame `44`, the full body spans `x ≈ 310..570`, centered squarely on `x = 440`. Because `H`'s `OUT` crossing was `+1 f` (`107` vs `106`), Visit `H-1` duration also missed by `+7 frames` (`69` vs `62`, allowance `±4 f`).
2. **Fish `I`, Visit 1 `IN` across Gate `T` (`y = 360`):** Predicted frame `706` vs reference frame `712` (`frame_error = -6`, allowance `±3 f`). Direct visual inspection of `dive.mp4` frames `706–715` confirms that at frame `706` almost the entire elongated body of Fish `I` is still above `y = 360` with only its snout touching the boundary; the full-body midpoint crosses `y = 360` at reference frame `712`.
3. **Fish `E`, Visit 1 duration:** Individual crossing errors (`IN` `+3 f`, `OUT` `-2 f`) stayed within `±3 f` each but accumulated in opposite directions to a `-5 frame` duration error (`115` vs `120`, allowance `±4 f`).
