# Evidence for game-drift-input-001

Give participants only [the instructions](../instruction.md) and the three files from [environment/assets/](../environment/assets/). This directory contains the hidden controller display. [NOTICE](../NOTICE) identifies the recording and its rights holders.

## Why the input is hard to recover

The direction of the car, the horizontal motion of the scene and the steering command can disagree for much of a slide. For example, for the six-frame windows beginning at F234 and F282, the mean horizontal flow above the car is leftward in both cases, about 2.44 and 3.71 pixels per frame in the solver's 352-pixel working view. Yet the corresponding six-frame steering means are −0.833333 and +0.833333. Over F246–251 the trigger balance reads −1, −1, +0.2, +0.7, +1, +1. Its mean is +0.15. Even the sign of the first frame is misleading.

The output represents the player's displayed inputs at capture time. Both triggers are nonzero in 55 of the 600 test frames and 89 of the 600 calibration frames. Several combinations can give the same difference. The task asks for the difference only. Averaging six displayed samples permits a brief reversal within a row, while changes and same-direction intensity contrasts keep a fixed-amplitude guess from earning full credit.

## Reconstructing the reference answer

[media.json](media.json) records the nonoverlapping source times, masks, crop coordinates and file digests. Each of the 1,200 lossless controller images is paired with the corresponding game frame from the same source. The public videos are 768 × 256 views of the road. They omit the clock, watermark, player, score, dashboard, minimap and controller areas. The added fixed rectangle on the left covers the position of a transient experience notification. The two 134 × 88 crops in this directory preserve the displayed controller without the rest of the scene.

[The audit](audit.py) works on grayscale controller images alone.

1. Locate the left cap by normalized cross-correlation with a radial template in a 29 × 29 patch starting at (20, 42). Interpolate the peak horizontally using its two neighbors. The center is x = 34.45 and a full throw is four pixels. Normalize, clamp to [−1,1] and round to tenths.
2. For each trigger, inspect rows 10 through 26 in a five-pixel strip centered at x = 37 or 96. The fraction of rows with mean luminance above 129 gives the fill. Round each fill to tenths before subtracting left from right.
3. Average the pairs over consecutive six-frame windows from F18 through F569 inclusive and round to six decimal places. The audit reproduces the entire public demonstration and all 92 scored pairs exactly.
4. Repeat the measurement using the centroid of the largest connected component of the cap and individual illuminated pixels in the central three columns of each trigger. The mean absolute difference in test steering is 0.006341 and the maximum is 0.10. The trigger differences agree in every test row. The alternative reading scores 0.9998 against the reference. The image solver still passes at 0.8026 when scored against the alternative.

## Inferring inputs from the public assets

[The reference solver](../solution/inverse.py) uses the two videos and demonstration JSON at run time. Development involved examining recorded inputs and comparing variants on this recording. The score establishes feasibility for this particular interval. It does not estimate performance on a new run.

- Estimate mean and median horizontal optical flow above the roof. Use the worked example to fit a family of regularized linear filters with different lags and averaging widths. Estimate the response scale on the example and average the bounded predictions.
- During a fast turn, compare two ten-frame windows of background velocity whose starts are twelve frames apart. A large change can expose countersteering while the scene is still moving in the original direction. When steering is ambiguous, use local flow near the rear of the car to account for close barriers.
- Estimate a braking signal from both rear lights. Suppress the signal in scenes where the lights stay bright for most of the clip. Use the increase in scene speed on entry into a rapid slide to estimate a simultaneous throttle lift. Brake lights can be obscured by a fence, and apparent speed includes camera motion. The solver uses no speedometer, tachometer or ABS information.

| Scored track | Level | Change | Intensity | Intensity pairs |
| --- | ---: | ---: | ---: | ---: |
| Steering | 0.8472 | 0.6916 | 0.6317 | 413 |
| Trigger balance | 0.9772 | 0.7993 | 0.7670 | 953 |

The calibration interval has 620 and 787 eligible intensity pairs respectively. Pairs share rows and are statistically dependent. Quality on the test interval is 0.80062158. The margin is only 0.00062158. Changes to the video encoder or optical flow implementation may affect this decision. Reward requires at least 0.80 before rounding and all six minima. The largest steering error occurs at F420 and the largest trigger error at F498.

## Reproduction

From the task directory, use fresh temporary directories. The solver and the audit use NumPy and OpenCV. The verifier uses Python's standard library.

```bash
ws="$(mktemp -d)"
logs="$(mktemp -d)"
cp -R environment/assets/. "$ws/"
VLE_WORKSPACE_DIR="$ws" bash solution/solve.sh
VLE_WORKSPACE_DIR="$ws" VLE_LOG_DIR="$logs" bash tests/test.sh
python3 -B authoring/audit.py
python3 -B authoring/checks.py "$ws/answer.json"
python3 -B authoring/verify_source.py
OPENBLAS_NUM_THREADS=1 python3 -B authoring/baselines.py
```

[verify_source.py](verify_source.py) uses ffprobe to check the hashes, dimensions, stream counts and all timestamps of the four packaged videos. The public road views and private controller crops use identical source frame ranges, [252, 852) and [1872, 2472). Both filters select frames by index before retiming them to 30 fps. The source presentation timestamps in [media.json](media.json) retain the original time base.

For an optional byte-for-byte reconstruction, supply a local copy of the exact 852 × 480 video stream identified by the SHA-256 in the script. Run `python3 -B authoring/verify_source.py --source /path/to/part6.mp4 --output "$(mktemp -d)"`. All four hashes matched locally with FFmpeg 8.1.2 and libx264. Other encoder builds may produce different bytes. Neither the agent nor the verifier needs the source recording.

The offline Harbor 0.31.0 oracle earned 1 and nop earned 0. A Docker Compose override set the runtime network mode to `none`. The manifest keeps the scheduler's `public` setting. All 184 numeric predictions agreed exactly between the Windows and Linux runs. Nine malformed-output probes received zero and exited normally.

## What the controls show

[checks.py](checks.py) generates [29 controls](checks.json) and separately tests three synthetic cases just below, exactly at and just above 0.80. Only the first of the three is rejected. The following simulations deliberately supply varying amounts of hidden information to test the scoring rule.

| Simulated submission | Quality | Reward |
| --- | ---: | ---: |
| Copy the calibration curve | 0.1722 | 0 |
| True steering, right trigger always fully dominant | 0.6816 | 0 |
| Correct signs, one fitted magnitude per track | 0.6214 | 0 |
| Every value at 49% of its true amplitude, all six minima met | 0.7903 | 0 |
| True steering, trigger balance compressed to 23% and shifted up by 0.60 | 0.8205 | 0 |
| Exact values every 0.6 s with linear interpolation, best of three phases | 0.7714 | 0 |
| Exact values every 0.4 s with linear interpolation, worse of two phases | 0.8309 | 1 |
| True values rounded to the nearest half unit | 0.9828 | 1 |

The 0.8205 case misses the trigger change and intensity minima. Good timing with coarse but meaningful strength estimates is sufficient. None of these simulations measures how well a human can infer the inputs from the images.

## Controls without video

Replicating a demonstration is a particularly strong shortcut to check because the two source clips have equal duration. For each predicted column, take either raw example column, in either time direction, optionally flip the sign and rotate the frame sequence by any integer offset modulo 600. Then form the required six-frame averages. This gives 4,800 transformations per output column. Even selecting the highest score for each column with knowledge of the official answer gives at most 0.4553 overall. No candidate meets all the minima on either column. This bound concerns only those transformations.

For a different check, fix arbitrary predicted magnitudes and give them independent fair signs. With reference steering g, the chance of reaching level 0.65 on steering alone is at most exp(−0.65² ∥g∥² / (2 max |g|²)), approximately 0.00006905 here. To see this, the necessary dot product is at least 0.65 ∥p∥ ∥g∥ by the arithmetic–geometric mean inequality. The moment generating function of the signed dot product is bounded by exp(t² ∥p∥² max |g|² / 2) since cosh(x) ≤ exp(x²/2). Optimize the exponential tail bound over t. Zero predictions fail directly. Correlated guesses and strategies with video fall outside this calculation.

## Can a generic regression recover both traces?

[baselines.py](baselines.py) also fits ridge regression on the 92 example rows. Each prediction uses three consecutive six-frame feature averages. For each feature set, the script tries seven lags from −12 to +24 frames and five penalties. Only the demonstration is used to fit coefficients and standardize features. The table gives the best quality **after looking at the scored labels**, a favorable bound for these 140 fits.

| Features | Highest quality | Passes |
| --- | ---: | ---: |
| 16 × 6 color thumbnails | 0.3114 | 0/35 |
| Frame differences of those thumbnails | 0.3124 | 0/35 |
| Mean and median background flow | 0.4838 | 0/35 |
| Signed and absolute flow, rear motion and lamp response | 0.5158 | 0/35 |

Even choosing fits independently for the two outputs yields at most 0.6694. These results concern these specific features and filters. They leave open the performance of other models, including those that infer the dynamics of a slide.

## Development history and limits

The driving interval and reference display were fixed before these comparisons. A wider practice version with dashboard information scored 0.8324. Removing instruments, counters and source marks gave 0.7795 with a narrow crop and 0.7984 with the full road width. The latter result crosses the threshold on the secondary reading. We kept the primary reading and recorded it as a failure. Other variants using example-based response fitting, saturation, multiple flow scales and light-pulse alignment scored 0.7931–0.7966.

The final parameter search used five development windows. These were the supplied example, two disjoint intervals from the same recording, and the center twenty seconds of two cached clips from different tracks in the same collection. The search ranked 729 steering configurations and 243 trigger configurations by unweighted mean track quality over those windows. It selected steering settings (4, 12, 10, 5, 3, 18) for lead, separation, window length, lower speed threshold, reversal scale and rear-flow width. The trigger settings (6, 7, 2.5, 0.95, 0.85) set the look-ahead, lower speed threshold, slope offset, braking scale and lift scale. The official interval was excluded from the ranking. Earlier development included looking at its labels and scores. The author result establishes feasibility with a narrow margin. A blind trial must be assessed separately.

| Development interval, source seconds | Final quality |
| --- | ---: |
| Same recording [35.449, 55.457) | 0.7037 |
| Same recording starting at 84.137, first 64 rows only | 0.4992 |
| Collection part 1 [52.552, 72.557) | 0.6908 |
| Collection part 2 [67.555, 87.560) | 0.5598 |

In the second extra interval a results screen replaces driving at local F438. For development we use rows covering F18–401 so every motion filter ends before that cut. Its full 92-row diagnostic was 0.4186. None of these extra intervals is a scored task item. Performance varies substantially with lighting and maneuver type. The displays in dark scenes can remain bright while the left trigger is released.

## Independent first attempt

One fresh Codex CLI session ran `gpt-6.3-astra` with reasoning effort requested at `max`. It saw only the English instructions, both road videos and the calibration JSON. The solver could run code and view images inside a non-root Linux container. Its root filesystem was read-only, its only mount was the working directory and the only network interface was loopback. The host communicated with the model service. Web search was disabled. No project instructions or previous messages were inherited. There were no hints, scores or second attempts.

The model ran 88 shell commands and viewed 63 images in 1,767.2 seconds. Two commands exited nonzero. The model submitted 92 pairs in the required format. See the [first submission](first_prediction.json) and the [environment, file hashes and scores](frontier.json).

| Track | Level | Change | Intensity | Weighted score |
| --- | ---: | ---: | ---: | ---: |
| Steering | 0.8855 | 0.8283 | 0.8098 | 0.8466 |
| Trigger balance | 0.9723 | 0.8323 | 0.7849 | 0.8765 |

All six minima were met. The first answer scored **0.8615134, reward 1** on the single task and 0.8632651 on the second measurement. The model reported using vehicle rotation, angular acceleration, lamp timing, camera motion and apparent vehicle size. Its four largest steering errors fell in F420–443, where a barrier and spectators obscured part of the car. It predicted 0.008 against a displayed mean of 1.0 in F432–437. The largest trigger error was in F498–503, with a prediction of 0.9899 against 0.1.

The first answer was scored after the session ended. The task inputs, verifier, reference labels and threshold were unchanged. To reproduce the primary score from the task root, run

```bash
logs="$(mktemp -d)"
VLE_PRED_FILE="$PWD/authoring/first_prediction.json" VLE_LOG_DIR="$logs" bash tests/test.sh
```

The pass supports feasibility from the supplied images and calibration. It also means this trial does not demonstrate the model failure required for custom inverse methods in §2.1 of the design guide. No skilled-player trial is available.
