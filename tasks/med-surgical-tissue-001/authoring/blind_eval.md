# Airgapped Flagship Blind Evaluation (`med-surgical-tissue-001`)

Both flagship models were evaluated blind under strictly airgapped offline execution (`web_search = 0`, network denied via OS sandbox, workspace containing only `clips/clip_01.mp4 .. clip_07.mp4` and `seeds.json`, with no access to `tests/`, `solution/`, `authoring/`, or any near-infrared ICG ground-truth masks). Each model had multi-turn tool access to Python 3.11 (`numpy`, `scipy`, `cv2`, `PIL`) and an image-inspection tool (`view_image`). Both submitted complete, schema-valid `/workspace/answer.json` files graded by the unmodified `tests/test.sh` and `tests/evaluate.py`.

## Summary

| Model | Effort | Turns | Wall time | Total tokens | Stop reason | Valid JSON | Clips passed | Landmarks passed | Max error (`<= 20.0 px`) | Binary Reward |
|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|
| `gpt-6.3-astra` | `xhigh` | 29 | 509.0 s | 692,148 | `stop` | Yes | 5 / 7 | 35 / 37 | 27.29 px (`> 20.0`) | **0** |
| `claude-opus-5-6` | `xhigh` | 7 | 174.3 s | 96,092 | `stop` | Yes | 7 / 7 | 37 / 37 | 16.69 px (`<= 20.0`) | **1** |

*(The task cleanly differentiates frontier models under identical airgapped execution while meeting VLE's flagship failure criterion on `gpt-6.3-astra xhigh`.)*

## Failure Attribution (`gpt-6.3-astra xhigh`, `reward = 0`)

`gpt-6.3-astra xhigh` fully understood the prompt, coordinate convention, and output schema (`valid = true`), passing 35/37 landmarks across all 7 clips (including 100% of `clip_02`, `clip_03`, `clip_04`, `clip_05`, and `clip_07`). Both failures occur on high-displacement, non-rigidly stretched tissue sites adjacent to active robotic gripper manipulation:

1. **`clip_01.P10` (`seed = [851.6, 475.3]` -> infrared GT `[1098.1, 585.1]`, displacement `269.8 px`):** Situated right beside the metallic robotic grasper pulling the soft tissue lobe across the right side of the endoscopic view. Astra drifted **`27.29 px`** (`> 20.0 px` allowance) during the large non-rigid stretch, whereas the pixel-only FB-consistent LK grid oracle reached `10.8 px` (`claude-opus-5-6` reached `13.47 px`).
2. **`clip_06.P09` (`seed = [874.2, 391.6]` -> infrared GT `[735.9, 364.1]`, displacement `141.0 px`):** Among 12 simultaneously tracked surface points under elastic tissue shearing and specular highlights, Astra drifted **`23.62 px`** (`> 20.0 px` allowance), whereas the blind oracle reached `<= 14.05 px` (`claude-opus-5-6` reached `<= 16.69 px`).
