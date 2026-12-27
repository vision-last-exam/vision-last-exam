# Airgapped Flagship Blind Evaluation (`phys-convection-overturn-001`)

Flagship evaluation was performed blind under strictly airgapped offline execution (`web_search = 0`, network denied via OS sandbox, workspace containing only `beakers/run_01.mp4 .. run_13.mp4`, with no access to `tests/`, `solution/`, `authoring/`, or any thermocouple logs). The model had multi-turn tool access to Python 3.11 (`numpy`, `scipy`, `cv2`, `PIL`) and an image-inspection tool (`view_image`). The submitted `/workspace/answer.json` was graded by the unmodified `tests/test.sh` and `tests/evaluate.py`.

## Summary

| Model | Effort | Turns | Wall time | Total tokens | Stop reason | Valid JSON | Runs passed | Max `initial_ml` err | Max `overturn_s` err | Max `terrace_ml` err | Binary Reward |
|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|---:|
| `gpt-6.3-astra` | `xhigh` | 33 | 393.8 s | 707,782 | `stop` | Yes | 11 / 13 | 17 mL (`<= 35`) | 58 s (`> 40`) | 65 mL (`> 55`) | **0** |
| `claude-opus-5-6` | `xhigh` | 7 | 77.6 s | 153,390 | `stop` | Yes | 11 / 13 | 13 mL (`<= 35`) | 58 s (`> 40`) | 75 mL (`> 55`) | **0** |

## Failure Attribution (`gpt-6.3-astra xhigh` & `claude-opus-5-6 xhigh`, both `reward = 0`)

Both flagship models understood all schema rules, 5.0 s/frame time scaling, beaker graduation calibration, and the trapped non-terrace regime (`run_09` `terrace_formed = false`, `terrace_ml = null`), each passing the same 11/13 laboratory runs cleanly (`initial_ml` within 17 mL / 13 mL across all 13 runs, `overturn_s` within 1–25 s on 12/13 runs). Both models independently failed on the exact same two runs due to genuine fluid-mechanics visual discrimination between faint diffusive dye plumes and the true sharp convective density interface:

1. **`run_08` (shallow initial layer, `initial_ml = 68 mL`, `overturn_s = 598 s`):** Both Astra and Opus predicted `overturn_s = 540 s` (`-58 s`, allowance `±40 s`). Direct frame inspection of `run_08.mp4` at `t = 500–600 s` confirms that at `t = 540 s`, `560 s`, and `580 s`, the dark concentrated bottom syrup layer remains flat and intact on the beaker floor beneath a faint rising yellow-orange diffusive halo; the bottom layer fully detaches and overturns right at `t ≈ 595–600 s`, matching the independent immersed bottom thermocouple plunge (`598 s`). Both models triggered prematurely on the faint diffusive halo.
2. **`run_11` (high-flux boiling run, `terrace_ml = 425 mL`):** Astra predicted `terrace_ml = 490 mL` (`+65 mL`) and Opus predicted `500 mL` (`+75 mL`, allowance `±55 mL`). Direct frame inspection of `run_11.mp4` at `t = 360–480 s` confirms that the crisp, deep-orange convective density terrace stabilizes right at `~425 mL` (just above the printed `400 mL` glass mark) for over `120 s` before later slow entrainment rises past `490 mL` around `t = 540 s`; both models placed the interface up inside the diffuse yellow upper plume.
