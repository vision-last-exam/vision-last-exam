# Airgapped Flagship Blind Evaluation (`bio-notum-fates-001`)

Flagship evaluation was performed blind under strictly airgapped offline execution (`web_search = 0`, network denied via OS sandbox, workspace containing only `notum.mp4` and `seeds.json`, with no access to `tests/`, `solution/`, or `authoring/`). The model had multi-turn tool access to Python 3.11 (`numpy`, `scipy`, `cv2`, `PIL`) and an image-inspection tool (`view_image`). The submitted `/workspace/answer.json` was graded by the unmodified `tests/test.sh` and `tests/evaluate.py`.

## Summary

| Model | Effort | Turns | Wall time | Total tokens | Stop reason | Valid JSON | Fate accuracy | Cells passed | Max div `dt` / `da` | Max ext `dt` / `dpx` | Max per `dpx` | Binary Reward |
|---|---|---:|---:|---:|---|---|---:|---:|---|---|---|---|---:|
| `gpt-6.3-astra` | `xhigh` | 43 | 658.7 s | 969,356 | `stop` | Yes | 32 / 32 | 31 / 32 | `1 f` / `87.06 deg` | `1 f` / `3.77 px` | `2.12 px` | **0** |

## Failure Attribution (`gpt-6.3-astra xhigh`, `reward = 0`)

The model fully understood the prompt, three-way fate schema (`divide`, `extrude`, `persist`), angle convention (`atan2(y2 - y1, x2 - x1) mod 180`), and coordinate system, accurately tracking 31/32 cells across 60 frames of dense flowing epithelial tissue (including all 7 extrusions within 1 frame / 3.77 px, all 12 persisting cells within 2.12 px, and 12/13 dividing cells within 1 frame and 8.83 deg). Failure occurred on a genuine fine-grained daughter-association / division-axis visual error:

- **Cell `C08` (`fate = "divide"`, reference `event_frame = 51`, `division_angle_deg = 111.94°`):** Astra predicted `event_frame = 52` (`dt = 1`, within `±2 f`) but `division_angle_deg = 19°`, an undirected angular error of **`87.06 deg`** (nearly orthogonal; allowance `±15.0 deg`). Direct pixel inspection of `notum.mp4` frames `49–53` around the tracked mother centroid `(482, 166)` at frame `50` confirms that cell `C08` swells into a round mitotic cell and cleanly divides at frame `51` into an upper-right daughter at `(489.9, 153.5)` and a lower-left daughter at `(478.8, 180.8)` (`111.94°` axis, separated by a ~22° wall). At frame `52`, Astra confused a nearly horizontal pair of adjacent polygons / the wall orientation (`19°`) for the daughter-centroid axis.
