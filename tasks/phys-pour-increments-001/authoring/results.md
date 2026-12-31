# Trials on the replacement media

One new OpenLux session per effort, requested model `gpt-6.3-astra`.
Each session had a persistent offline Python workspace containing only the
three hashed inputs. The API received the exact prompt, tool outputs
and requested image previews. No web tools or verifier feedback were
available. The limit was 32 Python rounds in 7,200 wall seconds with
one CPU and 4 GiB. Both sessions resumed from their original checkpoints
after an upload timeout. Elapsed time and prior tool calls were retained.
Provider-internal reasoning effort is not independently verifiable.

| Effort | Python calls | Previews | Within 18 mL | Reward | MAE (mL) | Max (mL) | Misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| high | 32 | 31 | 10/12 | 0 | 12.852 | 42.060 | q05, q09 |
| xhigh | 32 | 38 | 11/12 | 0 | 8.118 | 31.160 | q09 |

This is a single coupled observation. The same receiver permutation,
clock rates and acoustic model affect all entries. Counts are descriptive,
not estimates of an independent per-pour or population pass probability.

## Signed errors in nominal mL

Positive means overestimation. Targets come from the two full-video
measurements. Neither the calibration nor the grading threshold changed
in response to the trials.

| ID | Target | High error | XHigh error |
| --- | ---: | ---: | ---: |
| q00 | 133.83 | +16.670 | +7.170 |
| q01 | 174.51 | +2.190 | -7.510 |
| q02 | 184.65 | +8.350 | -2.650 |
| q03 | 146.93 | +4.570 | +2.070 |
| q04 | 170.72 | +4.780 | +2.280 |
| q05 | 181.03 | +32.170 | +17.970 |
| q06 | 136.56 | +12.940 | -0.560 |
| q07 | 139.06 | +11.440 | +0.940 |
| q08 | 142.29 | -2.590 | -11.290 |
| q09 | 155.84 | +42.060 | +31.160 |
| q10 | 147.92 | -0.720 | +1.080 |
| q11 | 99.26 | +15.740 | +12.740 |

## Dependence on the optical definition

Both efforts overestimate q09. The smaller miss is 31.16 mL. For q09 the
independent local-edge check differs by 6.76 mL and the combined strip,
row and timestamp perturbation changes the optical reference by at most
11.51 mL. Even the most favorable direction of either change leaves both
answers outside 18 mL. See [questions.json](questions.json). XHigh was
only 0.03 mL inside the limit on q05. One XHigh Python call returned a
nonzero status. Both sessions eventually produced valid answers.

Run [sensitivity.py](sensitivity.py) to examine two other definitions.
Taking the median of strip changes instead of the difference of two
medians gives Oracle 12/12, High 10/12 and XHigh 10/12. Substituting
the historical coarse visual readings would give Oracle 7/12, High
12/12 and XHigh 11/12. Those readings disagree with the full motion
tracks by up to 34.00 mL. They are included as a caution about the
measurement definition and were never used for grading.
