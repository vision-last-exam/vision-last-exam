# Blind trials

Each trial started in a new Codex context with only instruction.md and the public assets. Python, OpenCV, NumPy, SciPy and local shell execution were available. The shell sandbox denied network access, and web search was unused. The requested working time was approximately 16 minutes per session, shorter than the full task budget. These are small-sample self-evaluations. No grader output was returned during solving.

| Model | Run | RMS in px | Within 18 px | Reward |
| --- | ---: | ---: | ---: | ---: |
| GPT-6 Astra | 1 | 6.38 | 14/14 | 1 |
| GPT-6.2 Astra | 1 | 6.11 | 14/14 | 1 |
| GPT-6 Astra | 2 | 6.37 | 14/14 | 1 |
| GPT-6.2 Astra | 2 | 5.41 | 14/14 | 1 |
| GPT-6.3 Astra | 1 | 5.34 | 14/14 | 1 |
| GPT-6.1 Terra | 1 | 14.64 | 11/14 | 1 |

- [a.json](a.json) · GPT-6 Astra, run 1. Estimated relative offsets of 0.21 and 2.45 frames and fitted individual flight planes with contact continuity. Alternative constrained models disagreed by 20–35 px in horizontal position near C frames 150 and 158.

- [b.json](b.json) · GPT-6.2 Astra, run 1. Used court markings and net posts, then estimated depth from the adjoining stereo intervals. Fitted gravity and drag to B across contacts at 139.87 and 162.55, with an earlier 1.44 px RMS check on visible C.

- [c.json](c.json) · GPT-6 Astra, run 2. Jointly fitted the cameras, net landmarks and individual flights to the available stereo observations. Scored 2.28 px RMS on held-out visible C. Alternative predictions differed by up to 2.32 pixels.

- [d.json](d.json) · GPT-6.2 Astra, run 2. Used 519 court-line measurements, background subtraction and a joint 3D flight model. Withholding 40 visible frames from A and C gave 5.7 px RMS in C. Near C frames 150–166 a half-frame shift can change the projection by about 12 px.

## Follow-up after initial review

GPT-6.3 Astra and GPT-6.1 Terra ran once each after the initial review. Each received byte-identical copies of the original five inputs in a separate local workspace. The shell ran under a macOS sandbox with network access denied. Each returned one answer before scoring. Times and tool counts come from session metadata. A tool call can include several shell commands. The methods and internal checks below are the agents' own reports. All target errors use the submitted evaluator and the original labels.

- [e.json](e.json) · GPT-6.3 Astra, run 1. Used court lines and shared ball tracks to estimate the camera geometry and a 2.43-frame C delay relative to B. Fitted three connected 3D flights with gravity, drag and spin. Reported 5.75 and 2.73 px RMS when withholding earlier C arcs and part of A. The largest error was 10.76 px at C frame 150. Session duration 7 min 24 s, 36 top-level Codex tool calls.

- [f.json](f.json) · GPT-6.1 Terra, run 1. Calibrated the cameras from shared landmarks and tracked ball positions. Used continuity and fitted acceleration to constrain the flight seen only by B. Reported about 2–5 px RMS when withholding parts of visible C. The largest error was 34.32 px at C frame 158. Session duration 12 min 21 s, 65 top-level Codex tool calls.

Replay an answer from the task directory with `python tests/evaluate.py authoring/pilot/a.json tests/gt.json /tmp/reward.txt /tmp/report.json`, substituting the desired file name.

The largest point error in each of the six answers occurs between C frames 142 and 166. The peaks for a through f are at frames 166, 150, 166, 142, 150 and 158, respectively. In the Terra answer, frames 150, 158 and 166 account for 70.5% of the total squared error. At 158 the prediction is 33.61 pixels left and 6.96 pixels above the recorded centre. The other five answers are within 8 horizontal pixels there. This is a post hoc diagnostic. Only the pooled RMS over all 14 samples is graded, and all six runs pass.

## What a good fit on visible frames can miss

Run `python authoring/transfer_check.py` from the task directory. The first four rows use the same ball detections, net landmarks, fitted clock offset and camera transfer. They change only the reconstruction of the 60 absent A frames. The final row changes only the lag relative to the reference.

| Reconstruction | C lag in frames | Visible RMS in px | Target RMS in px |
| --- | ---: | ---: | ---: |
| Quadratic outer flights and perspective weighting | 2.197 | 5.94 | 10.59 |
| Uniform progress between contacts | 2.197 | 5.94 | 14.75 |
| Linear outer flights | 2.197 | 5.94 | 31.45 |
| Straight interpolation across the gap | 2.197 | 5.94 | 158.21 |
| Reference with a three-frame lag | 3.000 | 6.83 | 33.45 |

The visible column uses seven interleaved folds of the early calibration frames. Only the projection fit excludes each fold. Timing, landmarks and detections are shared, and only directly detected C positions are scored in that column. The target column uses all calibration frames, rounds the predicted coordinates and compares them with the 14 withheld measurements. These are paired controls on one recording. They add no blind trials.

The identical visible errors follow from the common prefix. While A is absent, motion almost along B's viewing axis hides much of the transverse motion in A. The model has to use the neighboring flights to estimate depth through two touches. Uniform progress passes here, so the particular perspective weighting is optional. The table uses Python 3.13, NumPy 2.2.6 and OpenCV 4.12.0. Different decodes shift the detected centres and timing slightly. The earlier [authoring controls](../README.md#controls) use a separate decode.
