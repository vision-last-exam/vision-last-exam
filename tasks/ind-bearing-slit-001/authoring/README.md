# Can a one-pixel slit count two different rotations inside a bearing?

## Where the decision changes

With the true shaft counts, the least-squares ratio still produces a 0.02250-turn peak error and a 0.00961-turn RMS error on the cage, beyond 0.016 and 0.008. At F060, the counts are 17.8644841 and 6.7240410. At F123 they are 85.2957104 and 32.2218714. Their permissible ratio intervals are disjoint. This is why the eightfold texture on the cage matters even though shaft phase predicts most of its motion.

Calibration views locate the shaft notch and the repeating ball pattern on row 426. Fit periodic intensity templates, then use the bounds on speed and speed change to unwrap the shaft and track the cage phase around the estimated ratio. The shaft integer path is unique in the tested phase intervals up to ±0.05 turn. Moving the trigger alignment by one raw frame either way keeps both counters inside the stated peak and RMS bounds.

## Source and labels

Independent optical channels in variable.mat count 58 marks per shaft turn and 32 per cage turn. Camera trigger edges locate both counts at each of the 274 scan rows.

Use the 2,000 fps variable-speed recording. Calibration uses original frame 30 and every twelfth frame through 1098. The test starts at frame 1260 and advances by 80 frames. Track5 gives trigger edges, Track6 shaft pulses and Track1 cage pulses. Take rising edges through 2.6 and discard repeat edges separated by at most 12 samples. Interpolate the pulse counts at the triggers and subtract the initial reading. The pulse counts fix the scale.

[Zenodo](https://zenodo.org/records/13707571) · `10.5281/zenodo.13707571` · CC-BY-4.0. See `../NOTICE` for credits and `source.json` for the source records.

## Measurement checks

The video-to-trigger offset is estimated. The concentration of the optical cage harmonic against the visual harmonic peaks at trigger index frame + 2, also after excluding every distributed frame. Replacing +2 by +1 or +3 still passes with the same predicted counters. The zero-offset and +4 checks fail. Those results and the unwrapping controls are in controls.json.

The trigger sweep evaluates the same predicted counters against adjacent offsets. See `controls.json`.

## Independent evaluation

GPT-6.3 Astra xhigh received the prompt and assets in a fresh context with offline instructions (`web_search = 0`). Both counters passed at 273 times. The model used calibration textures and speed limits. Even with the exact shaft trace, F060 requires a constant ratio ≤ 0.3772872 and F123 requires ≥ 0.3775790.

A separate context received only the ten task prompts. This answer scored 0.

`runs.json` records the evaluations. `visual.json` and `text.json` are the answers scored by the verifier. `iterations.json` records all 4 tested versions of this idea, each with one successful visual run.

## Reproduce

From the task root use Python 3.11 with NumPy, SciPy and OpenCV.

```sh
python authoring/check.py
python authoring/diagnostic.py
python authoring/reconcile.py "PATH_TO_SOURCE"
```

The first command checks the frozen inputs and verifier, including both saved predictions. The second reproduces the comparison in `diagnostic.json`. For the last command, set `PATH_TO_SOURCE` to a directory containing rpm_variable.avi and variable.mat from the contest archive. The source check reads the public records independently of the visual solver.

To run the solver, copy `environment/assets` to an empty work directory, set `VLE_WORKSPACE_DIR` to that copy and run `python solution/compute.py`. The solver writes `answer.json` there. The verifier compares it with `tests/gt.json`. 1 for all 273 pairs in [0,500] with maximum errors at most 0.035/0.016 turn and RMS errors at most 0.017/0.008 turn for shaft/cage. Otherwise 0.
