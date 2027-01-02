# Blind trials

Each trial started in a new Codex context with only instruction.md and the public assets. Python, OpenCV, NumPy, SciPy and local shell execution were available. The shell sandbox denied network access, and web search was unused. The requested working time was approximately 16 minutes per session, shorter than the full task budget. These are small-sample self-evaluations, not official benchmark results. No grader output was returned during solving.

| Model | Run | Survey width in m | Reward |
| --- | ---: | ---: | ---: |
| GPT-6 Astra | 1 | 2.685 | 0 |
| GPT-6.2 Astra | 1 | 5.995 | 1 |
| GPT-6 Astra | 2 | -3.145 | 0 |
| GPT-6.2 Astra | 2 | 4.756 | 0 |

- [a.json](a.json) · GPT-6 Astra, run 1. Used stereo matching and multiview footprint fitting. Estimated 77.2 m travel and 6.54 m width. The scale error dominated the placement.

- [b.json](b.json) · GPT-6.2 Astra, run 1. Estimated 73.8 m travel from stereo and temporal matches, then fitted the rectangles to a point cloud. Estimated width 6.59 m. Uncertainty in the headings of G and L remained.

- [c.json](c.json) · GPT-6 Astra, run 2. Reconstructed stereo points and tracked features through time. A scale estimate of 80.1 m changed the third removal and gave a predicted width of 6.99 m.

- [d.json](d.json) · GPT-6.2 Astra, run 2. Used bundle adjustment with 18,326 observations of 2,911 landmarks, corrected a horizontal disparity bias and fitted rectangular bodies to the point clouds. Predicted 6.10–6.21 m clearance on two fitted maps.

Replay an answer from the task directory with `python tests/evaluate.py authoring/pilot/a.json tests/gt.json /tmp/reward.txt /tmp/report.json`, substituting the desired file name.
