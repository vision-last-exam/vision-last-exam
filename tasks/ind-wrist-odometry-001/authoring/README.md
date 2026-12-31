# Two wrist paths from a single overhead camera

## What can be recovered

The observable is a wrist pivot in the local base frame of either arm. This is a forward-kinematic quantity. It requires only the first three axes of each arm. The rest of the wrist can rotate with the pivot stationary. A gripper tip, a cable crossing or a point on the table generally moves differently.

The base fixes left versus right. The moving elbow, white link edges and dark housings constrain the yaw and two pitches. Their apparent thickness, foreshortening, the direction of the elbow bend and the separation of the two housings help resolve depth. The 787 calibration samples span the first ten takes. A single image can be ambiguous during an exit or a crossing. The targets use ten-frame means and a fraction of accurate windows, with local coverage and path-length tests. No claim of exact depth from an isolated occluded pixel is needed.

The distance in this task is the length of a polygon formed by the rounded one-second means. Every displacement uses two consecutive means. A single bad mean may spoil two increments. The maximum error over *every prefix* counts, including windows outside the 25 mm tolerance. The exact unrounded continuous path length, cable topology and force cannot be inferred from this recording.

## Independent measurements

The source is the [Ai2 untangling recording](https://huggingface.co/datasets/allenai/25012026-untangle-15/tree/5f8c2e9fd1efd4911d7bb4e1e9dc4676e04236ab). Source paths, hashes, version, camera and manufacturer reference are in `sources.json`. The source indices for the two files begin at 0 and 46,138. Within each file retain frames 0, 3, 6, … in presentation order, including across take boundaries. Each file starts a new sampling clock. The 92,420 original rows produce 30,808 frames at 10 Hz. The camera image and measured joints share a source row. No action commands or machine-generated position labels enter the key.

The file boundary determines the calibration split. Public samples are the union of every twentieth frame before 15,380 and the calibration frames listed in `calibrate.py`. All 20 subsequent takes are assessed. Within each scored take start at the first retained frame and use every full ten-frame block. The final partial block is ignored. The schedule, thresholds and media remained fixed across the two blind trials. No window or scored take was filtered by model performance.

`verify.py` checks the hashes, image and sensor specifications, source frame and take indices and video timestamps. It reconstructs all six coordinates from measured `observation.state` channels 0–2 and 7–9. A direct kinematic chain and a separate rotation-matrix implementation agree on 9,210 rounded numbers. Inserting the more precise home positions from the [YAM v1 specifications](https://github.com/i2rt-robotics/i2rt/blob/8ab8d6f4cb74c311c9b9044e4a67650a70d63bc9/i2rt/robot_models/arm/yam/v1/README.md) changes a pivot by less than 0.004 mm. Both calculations use the same set of measured angles.

## Scale and uncertainty

25 mm is about one tenth of the 245 mm forward offset. On public frames with at least three of five template landmarks inside the view and a full-rank local projection Jacobian (684 left, 696 right), `resolution.py` propagates independent one-pixel RMS coordinate noise through the local inverse. The estimated 90th percentiles are 15.9 and 14.4 mm. This diagnostic assumes visible template landmarks and a fixed camera. It excludes 103 and 91 *calibration* frames, respectively, and cannot bound errors under truncation, calibration bias or occlusion. It excludes no scored window. As a timing check, a shift of one original 30 Hz row in either direction keeps all windows within tolerance. At two rows both directions still pass globally, locally and on cumulative distance. A full 10 Hz frame shift fails.

The permitted prefix drift has a 250 mm floor for short trajectories and a 5% relative allowance for longer ones. It applies to the exact Euclidean distances defined in the task. `check.py` covers inclusive spatial and drift thresholds, exact count boundaries, take resets, compensating errors with correct final distance, invalid JSON and incorrect shapes.

### Field of view

A nominal wrist center can lie beyond the edge even when other parts of the mechanism remain visible. The projection is an estimate from the public calibration. It does not certify visibility. In a retrospective check, one or both wrists project outside the image in all ten frames of 53 windows. For 41 of them the elbow of that same arm also stays outside. The reference recovers both positions in 37 of the 53. Assigning zero position credit to every one of these windows would leave exactly 1,382 correct, with all 20 takes above the local threshold. Moving that diagnostic boundary inward by one pixel would leave only 1,381. The per-window margin is limited.

A separate test replaces those wrists by straight-line interpolation of neighboring predictions within each take, holding endpoints. This violates five of the 40 distance constraints. Under the normal image-based reconstruction all 40 pass. A cyclic time shift of the estimates within each affected subset preserves their distribution but reduces the per-arm counts from 25/35 and 18/24 to at most 15/35 and 3/24. These tests are diagnostics, not a proof of per-frame uniqueness. Only the diagnostic uses the source-derived visibility mask. Neither solution nor grader uses it.

## Reference inference and training separation

The offline program reads the task video, schedule and fixed camera and image models in `solution/`. The learned priors are ordinary image-to-three-angle models. The landmark heads estimate twelve spatial heatmaps per arm. Neither receives a frame number, window index, episode index, target table or identifier. The camera fit uses approximate housing positions in 21 **public** frames. Each estimator sees a reflected or unreflected 96-pixel crop. The two regressor outputs and two sets of heatmaps are averaged, with subpixel peak estimation. A damped fit of the articulated mechanism to the heatmap peaks downweights outliers. The wrist coordinates are computed in millimeters before averaging and rounding. There is no row lookup. The distance statistic is reconstructed by the verifier.

An early estimator learned from the calibration prefix and optical flow was inadequate (758/1,535 paired windows). For the submitted solution we also trained on public [session 17](https://huggingface.co/datasets/allenai/25012026-untangle-17/tree/93a1f7692953f210f709dfec8cc3ace58308e449) and [session 16](https://huggingface.co/datasets/allenai/25012026-untangle-16/tree/b57a348e581aecb9e83cc09c9c95394220aa90cb), from the same apparatus. These separate takes supply reusable visual supervision. No new external file is required during the task. Exposure to this apparatus is a limitation on claims about other workcells.

A cross-recording audit found shared states near take boundaries. Exclude all of take 10 in session 17 and takes 1, 10, 20 and 21 in session 16, using one-based numbering. The two training streams retain 19 and 24 demonstrations with 38,261 and 54,511 raw frames. We find no equal six-channel pose rows, full 14-channel states or exact 96 × 54 grayscale thumbnail matches across the three retained sets. These are exact checks. They cannot rule out every similar motion or visually similar rest position.

Training uses only the 787 labeled calibration images from the task (three copies for weighting) and frames of those separate sessions. The original-image model uses 18,555 auxiliary pairs of arm crops. The second uses 15,461 pairs from re-encoded auxiliary video. `training_audit.py` cross-checks the label records for both image banks and verifies the public image samples, in order. No training image or target is taken from the scored portion. Image estimation remains independent of the computation of the key.

## Reproduction

Run from the task root. The verifier needs only the Python standard library. Inference uses NumPy and OpenCV. The optional authoring tools were tested with Python 3.13.7, OpenCV 5.1.0, NumPy 2.3.2, SciPy 1.18.1, DuckDB 2.0.1 and FFmpeg 8.0.1. Training additionally uses PyTorch 2.16.0 and ONNX 1.24.0. Re-encoding and training may vary across software or hardware. The distributed weights are fixed.

```bash
python3 authoring/check.py
python3 authoring/audit.py
python3 authoring/resolution.py
python3 authoring/shortcuts.py
python3 authoring/perturb.py
python3 authoring/perturb.py --subpixel
```

For the optional raw audit, set `SRC` to the local directory of session 15 and `AUX` to the parent of `25012026-untangle-17` and `25012026-untangle-16`. Take only the versioned files specified in `authoring/sources.json` and `authoring/training_sources.json` and retain their relative paths. Use a fresh output directory as `WORK`. The source audit is separate from the solver. To reproduce inference without retraining use `authoring/check.py`.

```bash
python3 authoring/verify.py "$SRC" --render "$WORK/rebuilt.mp4"
python3 authoring/framing.py "$SRC"
python3 authoring/related.py "$SRC" "$AUX"
python3 authoring/check_views.py "$SRC" "$AUX"
python3 authoring/refit.py "$AUX" "$WORK/raw"
python3 authoring/codec_fit.py "$AUX" "$WORK/compressed"
python3 authoring/training_audit.py "$AUX" "$WORK/raw" "$WORK/compressed"
```

The first fit exports `model/prior.onnx` and `model/landmarks.onnx` for suffix `-1` and the second for `-2`. Both export the same camera. To test a refit in isolation use a copy of the task, install the new outputs there and rerun `authoring/check.py`. Refitting with full original recordings is outside evaluator runtime.

## Controls and blind evaluation

Seventeen no-video controls include stationary guesses and phase-aligned calibration replays. Their best score is 93/1,535. Seventy-six image controls span intensity, chromaticity and threshold features, nearest neighbors, kernel and linear ridge regression and temporal smoothing. Their best is 222/1,535. No control passes.

The unmodified reference scores 1,419/1,535. Its narrowest per-take result is 67/88 in take 27 (66 required). All eight further checks of the fixed estimator passed without retraining. These use intensity offsets of ±6, Gaussian blur with sigma 0.8 px, JPEG quality 85 and four combinations of ±0.5 px horizontal and vertical resampling. Paired counts ranged from 1,406 to 1,419. Several estimates land exactly on the local 75% threshold. The additional runs evaluate the reference, not the frontier model.

Two separate GPT-6.3 Astra xhigh sessions received only the fixed prompt and the two workspace files. The solver workspaces had code execution, no network and web search disabled. Both returned complete, valid answers within the time limit. Trial records in `frontier/` contain hashes, final submissions, exact one-based misses, per-take accuracy and peak errors in millimeters. The reported mistakes describe the outputs only.

| Trial | Elapsed (s) | Both within 25 mm | Takes ≥75% | Counters passed | Reward |
|---|---:|---:|---:|---:|---:|
| 1 | 3060.60 | 1335/1535 | 19/20 | 37/40 | 0 |
| 2 | 3092.03 | 1331/1535 | 18/20 | 36/40 | 0 |

A dash means that both counters passed. L or R identifies a counter whose peak deviation exceeded its allowance at least once.

| Take | Windows | Trial 1 correct | Counter misses | Trial 2 correct | Counter misses |
|---|---:|---:|---|---:|---|
| 11 | 72 | 67 | – | 63 | – |
| 12 | 42 | 37 | – | 40 | – |
| 13 | 43 | 38 | – | 35 | – |
| 14 | 53 | 42 | – | 38 | – |
| 15 | 78 | 67 | – | 72 | – |
| 16 | 82 | 73 | – | 65 | R |
| 17 | 147 | 135 | – | 138 | – |
| 18 | 60 | 46 | R | 50 | R |
| 19 | 78 | 67 | L R | 58 | R |
| 20 | 80 | 68 | – | 63 | – |
| 21 | 88 | 83 | – | 82 | – |
| 22 | 62 | 50 | – | 52 | R |
| 23 | 53 | 45 | – | 40 | – |
| 24 | 53 | 48 | – | 48 | – |
| 25 | 63 | 45 | – | 54 | – |
| 26 | 58 | 50 | – | 54 | – |
| 27 | 88 | 72 | – | 80 | – |
| 28 | 71 | 61 | – | 61 | – |
| 29 | 92 | 81 | – | 80 | – |
| 30 | 172 | 160 | – | 158 | – |

A separate variant made additional readings available every two seconds in the last twenty takes. GPT-6.3 Astra xhigh solved that different task (716/764). That result is excluded from the two trials above. Earlier joint-cycle prototypes on calibration footage were also solvable. Only one task using these recordings is proposed. No difficulty or novelty claim is made for those earlier versions.
