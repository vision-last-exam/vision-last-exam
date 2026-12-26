# Local verification

Reference: 360/360 checks; binary reward 1. GPT-6.1 Sol High independent local blind trials: 0/3 pass. All three complete answers and scorer receipts are included.

The exact task inputs and scorer hashes are in local-blind-input-manifest.json. Agent-visible assets reside under environment/assets; solution, tests, source provenance and validation are outside the agent environment. Local runs used separate input-only copies in fresh contexts on a shared host and no web/answer/scorer access or score feedback. The binary rule and physical tolerances were fixed before evaluating these trials.

From the task root, using Python with NumPy, SciPy, Pillow and OpenCV:

```bash
python authoring/reproduction/visibility.py environment/assets authoring/validation/answer-reference-local.json
python tests/evaluate.py tests/gt.json authoring/validation/answer-reference-local.json /tmp/reward.txt /tmp/report.json
python tests/evaluate.py tests/gt.json authoring/validation/sol-high-r1/answer.json /tmp/reward.txt /tmp/report.json
harbor run -p . --agent oracle --env docker
harbor run -p . --agent nop --env docker
```

The first two commands reproduce the image-only positive solution and local scoring; the last two are the official Harbor Oracle and Nop commands.
